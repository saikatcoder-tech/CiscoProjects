# Fieldwork employee directory

## Run it locally

1. Start FastAPI on port 8000. In PowerShell, from the `backend` folder, run `.\.venv\Scripts\python.exe -m uvicorn main:app` if you use the existing backend virtual environment. Keep the TiDB configuration in the backend.
2. In a second terminal, from the `frontend` folder, run `npm ci` if dependencies aren't installed, then `npm run dev`. Open the URL Vite prints.
3. Run `npm run lint` to check the code or `npm run build` to create a production build.

Vite forwards `/api/employees` to FastAPI's `/employees` route for local development and preview. If you deploy the built frontend, configure your host to forward `/api/*` to FastAPI and strip `/api` before forwarding. Keep this directory private unless the deployed API has authentication and authorization; employee records include salaries.

The committed npm lockfile uses `https://registry.npmjs.org/` so Vercel can install dependencies. When updating dependencies on a machine that defaults to an internal registry, pass `--registry=https://registry.npmjs.org/` to `npm install` and check that new lockfile URLs still use the public registry.

## How the code works

1. `src/main.jsx` starts React and wraps the app in `BrowserRouter`.
2. `src/App.jsx` holds the header, footer, and routes. The employee directory is at `/`.
3. `src/pages/EmployeeDirectory.jsx` loads the list and defines its search, add, edit, and delete requests using Axios. Each handler calls the API directly. An ID lookup that returns `404` shows “Employee not found.”
4. The same page returns the table and popups as JSX. Failed saves show a message in the popup. Successful saves update the list without reloading.
5. Tailwind classes style the JSX. `src/index.css` loads Tailwind and sets the shared font, colors, and focus styles.
