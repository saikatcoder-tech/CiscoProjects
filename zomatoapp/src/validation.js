const emailPattern = /^[^\s@]+@[a-z\d](?:[a-z\d-]*[a-z\d])?(?:\.[a-z\d](?:[a-z\d-]*[a-z\d])?)*\.[a-z]{2,}$/i
const phonePattern = /^\d{10}$/

export function validateAccount(values, signup) {
  const errors = {}
  const text = key => typeof values[key] === 'string' ? values[key] : ''
  const email = text('email').trim()
  const validEmail = email.length <= 254 && emailPattern.test(email)
  const password = text('password')

  if (signup) {
    if (text('name').trim().length < 2 || text('name').trim().length > 80)
      errors.name = 'Enter a name between 2 and 80 characters.'
    if (!validEmail) errors.email = 'Enter a complete email address, like you@example.com.'
    if (!phonePattern.test(text('phone'))) errors.phone = 'Enter a 10-digit phone number, without spaces.'
    if (password.length < 8 || password.length > 128 || !/\p{L}/u.test(password) || !/\d/.test(password))
      errors.password = 'Use 8–128 characters, including a letter and a number.'
    if (!text('confirm') || text('confirm') !== password) errors.confirm = 'Enter the same password in both fields.'
  } else {
    if (!validEmail && !phonePattern.test(email)) errors.email = 'Enter your email address or 10-digit phone number.'
    if (!password || password.length > 128) errors.password = 'Enter your account password (up to 128 characters).'
  }
  return errors
}
