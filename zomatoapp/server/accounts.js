import { createHash, randomBytes, scrypt, timingSafeEqual } from 'node:crypto'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { mkdirSync } from 'node:fs'
import { promisify } from 'node:util'
import { Buffer } from 'node:buffer'
import { env } from 'node:process'
import { DatabaseSync } from 'node:sqlite'
import { validateAccount } from '../src/validation.js'

const hashPassword = promisify(scrypt)
const digest = value => createHash('sha256').update(value).digest('hex')
const lifetime = 60 * 60 * 24

export function accountApi(directory = env.ZOMATO_ACCOUNT_DIR || join(homedir(), '.zomatoapp')) {
  mkdirSync(directory, { recursive: true, mode: 0o700 })
  const db = new DatabaseSync(join(directory, 'accounts.sqlite'))
  db.exec(`
    CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, phone TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, hash BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, account INTEGER NOT NULL REFERENCES accounts(id), expires INTEGER NOT NULL);
  `)
  return async (req, res, next) => {
    const route = req.url?.split('?')[0]
    if (!route?.startsWith('/api/auth/')) return next()
    const send = (status, data) => {
      res.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
      res.end(JSON.stringify(data))
    }
    const cookie = (req.headers.cookie || '').match(/(?:^|;\s*)zomato_session=([a-f0-9]{64})(?:;|$)/)?.[1]
    const setCookie = (value, age) => res.setHeader('Set-Cookie',
      `zomato_session=${value}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${age}${req.socket.encrypted ? '; Secure' : ''}`)
    try {
      if (route === '/api/auth/session' && req.method === 'GET') {
        const user = cookie && db.prepare('SELECT name FROM accounts JOIN sessions ON accounts.id = sessions.account WHERE token = ? AND expires > ?').get(digest(cookie), Date.now())
        return send(200, { user: user || null })
      }
      if (req.method !== 'POST') return send(405, { error: 'Method not allowed.' })
      if (req.headers['content-type']?.split(';')[0] !== 'application/json') return send(415, { error: 'JSON is required.' })
      if (route === '/api/auth/logout') {
        if (cookie) db.prepare('DELETE FROM sessions WHERE token = ?').run(digest(cookie))
        setCookie('', 0)
        return send(200, { ok: true })
      }
      const signup = route === '/api/auth/signup'
      if (!signup && route !== '/api/auth/login') return send(404, { error: 'Unknown account action.' })
      let size = 0
      const chunks = []
      for await (const chunk of req) {
        size += chunk.length
        if (size > 8192) return send(413, { error: 'Form data is too large.' })
        chunks.push(chunk)
      }
      let values
      try { values = JSON.parse(Buffer.concat(chunks).toString()) }
      catch { return send(400, { error: 'Invalid form data.' }) }
      if (!values || typeof values !== 'object') return send(400, { error: 'Invalid form data.' })
      const errors = validateAccount(values, signup)
      if (Object.keys(errors).length) return send(422, { error: Object.values(errors)[0] })
      const email = values.email.trim().toLowerCase()
      if (signup) {
        const salt = randomBytes(16).toString('hex')
        const hash = await hashPassword(values.password, salt, 64)
        const result = db.prepare('INSERT INTO accounts(name,email,phone,salt,hash) VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING')
          .run(values.name.trim(), email, values.phone, salt, hash)
        if (!result.changes) return send(409, { error: 'That email or phone number is already registered. Try logging in.' })
        return send(201, { ok: true })
      }
      const account = db.prepare('SELECT * FROM accounts WHERE email = ? OR phone = ?').get(email, email)
      const hash = await hashPassword(values.password, account?.salt || 'unregistered-account', 64)
      if (!account || !timingSafeEqual(hash, account.hash)) return send(401, { error: 'Email, phone number, or password is incorrect.' })
      const token = randomBytes(32).toString('hex')
      db.prepare('DELETE FROM sessions WHERE expires <= ?').run(Date.now())
      db.prepare('INSERT INTO sessions VALUES (?,?,?)').run(digest(token), account.id, Date.now() + lifetime * 1000)
      setCookie(token, lifetime)
      return send(200, { user: { name: account.name } })
    } catch (error) {
      console.error('Account request failed:', error.message)
      return send(500, { error: 'Account service is unavailable. Try again later.' })
    }
  }
}
