import { StrictMode, useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type Device = {
  device_id: string;
  name: string;
  device_type: string;
  ip_address: string;
  status: "online" | "offline";
};

type Inventory =
  | { state: "loading" }
  | { state: "error"; message: string }
  | { state: "ready"; devices: Device[] };

const deviceTypes = ["router", "switch", "server"] as const;
type DeviceRegistration = Pick<Device, "name" | "ip_address" | "status"> & {
  device_type: typeof deviceTypes[number];
};

async function registerDevice(device: DeviceRegistration) {
  let response: Response;
  try {
    response = await fetch("/devices", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(device),
    });
  } catch (error) {
    throw new Error("Could not reach the device API. Check the connection and try again.", { cause: error });
  }
  if (response.ok) return;

  if (response.status === 409) {
    throw new Error("The device API reported a conflict. Please try again.");
  }
  if (response.status === 422) {
    const body: unknown = await response.json();
    if (typeof body === "object" && body !== null && "detail" in body && Array.isArray(body.detail)) {
      const messages = body.detail.flatMap((issue: unknown) => {
        if (typeof issue !== "object" || issue === null || !("msg" in issue) || typeof issue.msg !== "string") return [];
        const field = "loc" in issue && Array.isArray(issue.loc) ? issue.loc.at(-1) : undefined;
        return [typeof field === "string" ? `${field}: ${issue.msg}` : issue.msg];
      });
      if (messages.length) throw new Error(messages.join(" "));
    }
    throw new Error("The device API rejected the registration. Check the form values.");
  }
  throw new Error(`The device API returned HTTP ${response.status}.`);
}

function isDevice(value: unknown): value is Device {
  return (
    typeof value === "object" &&
    value !== null &&
    "device_id" in value && typeof value.device_id === "string" &&
    "name" in value && typeof value.name === "string" &&
    "device_type" in value && typeof value.device_type === "string" &&
    "ip_address" in value && typeof value.ip_address === "string" &&
    "status" in value && (value.status === "online" || value.status === "offline")
  );
}

function useInventory(query: string | null, refresh: number): Inventory {
  const [result, setResult] = useState<{ query: string; refresh: number; inventory: Inventory }>();

  useEffect(() => {
    if (query === null) return;
    const controller = new AbortController();

    async function loadDevices() {
      try {
        const response = await fetch(query ? `/devices?${query}` : "/devices", { signal: controller.signal });
        if (!response.ok) {
          throw new Error(`The device API returned HTTP ${response.status}.`);
        }
        const data: unknown = await response.json();
        if (!Array.isArray(data) || !data.every(isDevice)) {
          throw new Error("The device API returned an unexpected response.");
        }
        if (!controller.signal.aborted && query !== null) {
          setResult({ query, refresh, inventory: { state: "ready", devices: data } });
        }
      } catch (error) {
        if (!controller.signal.aborted && query !== null) {
          setResult({ query, refresh, inventory: {
            state: "error",
            message: error instanceof Error ? error.message : "The request failed.",
          } });
        }
      }
    }

    void loadDevices();
    return () => controller.abort();
  }, [query, refresh]);

  return result?.query === query && result.refresh === refresh
    ? result.inventory : { state: "loading" };
}

function App() {
  const [refresh, setRefresh] = useState(0);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    const fields = new FormData(event.currentTarget);
    const name = String(fields.get("name") ?? "").trim();
    const deviceType = deviceTypes.find((type) => type === fields.get("device_type"));
    const ipAddress = String(fields.get("ip_address") ?? "").trim();
    const octets = ipAddress.split(".");
    if (!name || !deviceType) {
      setFormError("Enter a device name and select a device type.");
      return;
    }
    if (octets.length !== 4 || !octets.every((octet) => /^(0|[1-9][0-9]{0,2})$/.test(octet) && Number(octet) <= 255)) {
      setFormError("Enter a valid IPv4 address (for example, 192.168.80.10).");
      return;
    }

    setFormError("");
    setSubmitting(true);
    try {
      await registerDevice({
        name,
        device_type: deviceType,
        ip_address: ipAddress,
        status: fields.get("status") === "offline" ? "offline" : "online",
      });
      setFormOpen(false);
      setSuccess(`${name} was registered successfully.`);
      setRefresh((count) => count + 1);
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Could not register the device.");
    } finally {
      setSubmitting(false);
    }
  }

  const params = new URLSearchParams();
  if (search.trim()) params.set("search", search.trim());
  if (statusFilter) params.set("status", statusFilter);
  if (typeFilter) params.set("device_type", typeFilter);
  const query = params.toString();
  const fullInventory = useInventory("", refresh);
  const filteredInventory = useInventory(query || null, refresh);
  const inventory = query ? filteredInventory : fullInventory;
  const devices = inventory.state === "ready" ? inventory.devices : null;
  const allDevices = fullInventory.state === "ready" ? fullInventory.devices : null;
  const online = allDevices?.filter((device) => device.status === "online").length;
  const offline = allDevices && online !== undefined ? allDevices.length - online : undefined;

  return (
    <>
      <header className="topbar"><div className="shell brand">NetPulse</div></header>
      <main className="shell dashboard">
        <h1>Device dashboard</h1>
        <p className="intro">Monitor the status of your registered network devices.</p>

        <dl className="metrics" aria-label="Device summary">
          <div><dt>Total Devices</dt><dd>{allDevices?.length ?? "—"}</dd></div>
          <div><dt>Online Devices</dt><dd>{online ?? "—"}</dd></div>
          <div><dt>Offline Devices</dt><dd>{offline ?? "—"}</dd></div>
        </dl>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-header">
            <h2 id="inventory-title">Device inventory</h2>
            <button type="button" aria-expanded={formOpen} aria-controls="registration-form" disabled={submitting} onClick={() => {
              setFormError("");
              setSuccess("");
              setFormOpen(!formOpen);
            }}>Add Device</button>
          </div>
          {success && <p className="registration-success" role="status">{success}</p>}
          {formOpen && (
            <form id="registration-form" className="registration" aria-label="Register a device" aria-busy={submitting} onSubmit={submitDevice}>
              <fieldset disabled={submitting}>
                <legend>Register a device</legend>
                <div className="registration-fields">
                  <label>Device name<input name="name" required autoFocus /></label>
                  <label>Device type
                    <select name="device_type" required defaultValue="">
                      <option value="" disabled>Select a type</option>
                      {deviceTypes.map((type) => <option key={type} value={type}>{type}</option>)}
                    </select>
                  </label>
                  <label>IP address<input name="ip_address" placeholder="192.168.80.10" required /></label>
                  <label>Initial status
                    <select name="status" defaultValue="online">
                      <option value="online">Online</option>
                      <option value="offline">Offline</option>
                    </select>
                  </label>
                </div>
                {formError && <div className="registration-error" role="alert">{formError}</div>}
                <div className="registration-actions">
                  <button type="submit">{submitting ? "Registering…" : "Register device"}</button>
                  <button type="button" className="secondary" onClick={() => setFormOpen(false)}>Cancel</button>
                </div>
              </fieldset>
            </form>
          )}
          <div className="inventory-filters" role="group" aria-label="Inventory filters">
            <label>Search by name
              <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} />
            </label>
            <label>Status
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                <option value="">All</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label>Device Type
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
                <option value="">All</option>
                {deviceTypes.map((type) => <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>)}
              </select>
            </label>
            <button type="button" className="secondary" disabled={!search && !query} onClick={() => {
              setSearch("");
              setStatusFilter("");
              setTypeFilter("");
            }}>Clear Filters</button>
          </div>
          {query && fullInventory.state === "error" && (
            <p role="alert">Could not load the full device summary. {fullInventory.message}</p>
          )}
          {inventory.state === "loading" && <p role="status">Loading devices…</p>}
          {inventory.state === "error" && (
            <p role="alert">Could not load devices. {inventory.message}</p>
          )}
          {devices?.length === 0 && (
            <p role="status">{query ? "No devices match the current filters." : "No devices registered yet."}</p>
          )}
          {devices && devices.length > 0 && (
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Device inventory table">
              <table aria-labelledby="inventory-title">
                <thead>
                  <tr>{["ID", "Name", "Type", "IP address", "Status"].map((column) => (
                    <th scope="col" key={column}>{column}</th>
                  ))}</tr>
                </thead>
                <tbody>
                  {devices.map((device) => (
                    <tr key={device.device_id}>
                      <td><code>{device.device_id}</code></td>
                      <th scope="row">{device.name}</th>
                      <td>{device.device_type}</td>
                      <td><code>{device.ip_address}</code></td>
                      <td><span className={`badge ${device.status}`}>{device.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
