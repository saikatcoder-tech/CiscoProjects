# NetPulse Django inventory

This local exercise manages a device inventory through Django Admin. Status is
entered by a user, not measured by polling devices. The project uses only its
own SQLite database, `db.sqlite3` beside `manage.py`. The development settings
are for localhost, not production.

## Set up on Windows

Open PowerShell in the folder containing `manage.py`. This project was tested
with Python 3.15.0. Create the virtual environment only if it does not exist:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py showmigrations devices
```

Activation makes `python` refer to this project's interpreter. If script
execution is restricted, use `.\.venv\Scripts\python.exe` instead of `python`
without activating. `migrate` creates the database on first use and applies
the included schema; `[X] 0001_initial` means the devices migration is applied.

## Create an administrator and use CRUD

```powershell
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Run the first command interactively: enter your username, email and password
at the prompts. The password is not echoed. Do not put credentials in code.
Then run the second command and open <http://127.0.0.1:8085/admin/>.
Sign in and select **Devices**. Use **Add device** to create a record, select
a record to view or edit it, or use **Delete** and confirm to remove it.
The list is ordered by device ID; search by ID, name or IP and filter by type
or status. Stop the local server with Ctrl+C.

## Browse the read-only frontend

Open the [overview](http://127.0.0.1:8085/) for inventory totals, including
distinct locations, or the [inventory](http://127.0.0.1:8085/devices/) for
individual devices. These pages show stored records, not live network probes.
Search by part of a name, device ID, IP or location. Type and status filters
narrow the search together. **Apply filters** puts the selections in the URL
so you can bookmark the result; **Clear filters** restores the full list.
**Add Device** opens the Django Admin form and requires admin permissions.

### How a request becomes a page (MTV)

Browser -> URL -> view -> model/ORM -> SQLite -> template -> browser.
For example, the browser requests `/devices/?status=Offline`. The URL pattern
selects the inventory **view**, which uses the `Device` **model** and Django ORM
to select matching rows from SQLite. The view passes the results to the
inventory **template**, which extends the shared layout and renders the rows
as HTML. The browser displays that HTML with the project's plain CSS.
Searching and filtering never save records.

## Seed the training inventory

With the environment active and migrations applied, run:

```powershell
python manage.py seed_devices
```

On an empty inventory this adds 15 devices: five routers, five switches and
five servers across Chennai, Bengaluru, Hyderabad, Coimbatore and Mumbai.
The dashboard then shows **15 total, 11 online, 4 offline, 5 distinct locations**.
A second run creates zero devices. `existing` counts only matching seed IDs;
`current total` includes learner devices too. If an ID is already in use,
its fields are left untouched. The dashboard always reports the actual data.

## Query devices with the ORM

Run `python manage.py shell` and enter:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.OFFLINE)
Device.objects.filter(device_type=Device.Type.ROUTER)
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="dns")
```

`all()` builds a `SELECT` for device rows; `count()` returns `COUNT(*)`.
Exact filters add a `WHERE column = value` condition, while `icontains`
performs a case-insensitive substring match (like `LIKE '%dns%'` in SQLite).
Querysets are lazy: displaying or iterating them fetches results. None of
these queries changes inventory. Use `exit()` to leave the shell.

## Screenshot checklist

- [ ] Terminal: seed summary on first run and rerun.
- [ ] Overview: all four counts for the actual inventory.
- [ ] Inventory: full table, then search `dns` with Server and Offline selected.
- [ ] Admin device list: search by name, ID or IP and apply type/status filters.
- [ ] Inventory **Add Device** link: authenticated admin form (no save needed).
- [ ] Terminal: ORM examples, system check and passing tests. Keep credentials
  and unrelated learner data out of shared screenshots.

## Change the schema and test

After editing a model, generate and review a migration before applying it:

```powershell
python manage.py makemigrations devices
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

The dry run checks for model changes without a migration. Tests use a
separate temporary database, not the inventory you manage through Admin.
