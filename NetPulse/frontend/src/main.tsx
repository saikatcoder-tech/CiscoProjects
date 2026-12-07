import { StrictMode, useEffect, useState } from "react";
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

function App() {
  const [inventory, setInventory] = useState<Inventory>({ state: "loading" });

  useEffect(() => {
    const controller = new AbortController();

    async function loadDevices() {
      try {
        const response = await fetch("/devices", { signal: controller.signal });
        if (!response.ok) {
          throw new Error(`The device API returned HTTP ${response.status}.`);
        }
        const data: unknown = await response.json();
        if (!Array.isArray(data) || !data.every(isDevice)) {
          throw new Error("The device API returned an unexpected response.");
        }
        if (!controller.signal.aborted) {
          setInventory({ state: "ready", devices: data });
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setInventory({
            state: "error",
            message: error instanceof Error ? error.message : "The request failed.",
          });
        }
      }
    }

    void loadDevices();
    return () => controller.abort();
  }, []);

  const devices = inventory.state === "ready" ? inventory.devices : null;
  const online = devices?.filter((device) => device.status === "online").length;
  const offline = devices && online !== undefined ? devices.length - online : undefined;

  return (
    <>
      <header className="topbar"><div className="shell brand">NetPulse</div></header>
      <main className="shell dashboard">
        <h1>Device dashboard</h1>
        <p className="intro">Monitor the status of your registered network devices.</p>

        <dl className="metrics" aria-label="Device summary">
          <div><dt>Total Devices</dt><dd>{devices?.length ?? "—"}</dd></div>
          <div><dt>Online Devices</dt><dd>{online ?? "—"}</dd></div>
          <div><dt>Offline Devices</dt><dd>{offline ?? "—"}</dd></div>
        </dl>

        <section className="inventory" aria-labelledby="inventory-title">
          <h2 id="inventory-title">Device inventory</h2>
          {inventory.state === "loading" && <p role="status">Loading devices…</p>}
          {inventory.state === "error" && (
            <p role="alert">Could not load devices. {inventory.message}</p>
          )}
          {devices?.length === 0 && <p role="status">No devices registered yet.</p>}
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
