# Fieldwork employee directory

## Run it locally

1. Start FastAPI on port 8000. In PowerShell, from the `backend` folder, run `.\.venv\Scripts\python.exe -m uvicorn main:app` if you use the existing backend virtual environment. Keep the TiDB configuration in the backend.
2. In a second terminal, from the `frontend` folder, run `npm ci` if dependencies aren't installed, then `npm run dev`. Open the URL Vite prints.
3. Run `npm run lint` to check the code or `npm run build` to create a production build.

Vite forwards `/api/employees` to FastAPI's `/employees` route for local development and preview. If you deploy the built frontend, configure your host to forward `/api/*` to FastAPI and strip `/api` before forwarding. Keep this directory private unless the deployed API has authentication and authorization; employee records include salaries.

The committed npm lockfile uses `https://registry.npmjs.org/` so Vercel can install dependencies. When updating dependencies on a machine that defaults to an internal registry, pass `--registry=https://registry.npmjs.org/` to `npm install` and check that new lockfile URLs still use the public registry.

## How the code works

1. `src/App.jsx` opens the employee directory page.
2. `src/pages/EmployeeDirectory.jsx` keeps track of the list, ID search, and currently open popup. React state is data the page remembers; updating it makes React redraw the affected parts.
3. `src/api/employees.js` sends `GET`, `POST`, `PUT`, and `DELETE` requests to FastAPI and turns failed responses into messages the UI can show. An ID lookup that returns `404` is shown as “Employee not found.”
4. `src/components/EmployeeTable.jsx` turns each employee record into a table row. Its Edit and Delete buttons tell the page which employee you selected.
5. `src/components/EmployeeDialog.jsx` reads the popup form or asks for delete confirmation. If saving fails, it keeps the popup open and shows the error. After the API confirms success, the page updates its list without reloading.
6. `src/index.css` sets the shared fonts and colors. `src/App.css` styles the directory and popups, with a scrollable table on narrow screens.
