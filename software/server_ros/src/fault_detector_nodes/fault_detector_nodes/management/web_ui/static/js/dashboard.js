async function loadDashboard() {
    const message = document.getElementById("dashboard-message");

    try {
        const response = await fetch("/api/v1/config");

        if (response.status === 401) {
            window.location.assign("/login");
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load configuration");
        }

        const data = await response.json();
        const config = data.config;

        // Registered devices
        renderTable(
            "devices-table",
            Object.entries(config.devices),
            ([deviceId, device]) => [
                deviceId,
                device.monitor_id
            ]
        );

        // Monitors
        renderTable(
            "monitors-table",
            Object.entries(config.monitors),
            ([monitorId, monitor]) => [
                monitorId,
                monitor.printer_id ?? "Not associated"
            ]
        );

        // Printers
        renderTable(
            "printers-table",
            Object.entries(config.printers),
            ([printerId, printer]) => [
                printerId,
                printer.backend
            ]
        );

        message.textContent = "Configuration loaded successfully.";

    } catch (error) {
        message.textContent = error.message;
    }
}


function renderTable(tableId, entries, getColumns) {
    const tableBody = document.getElementById(tableId);

    tableBody.replaceChildren();

    if (entries.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.textContent = "No entries configured";
        cell.colSpan = 2;

        row.appendChild(cell);
        tableBody.appendChild(row);
        return;
    }

    for (const entry of entries) {
        const row = document.createElement("tr");
        const columns = getColumns(entry);

        for (const value of columns) {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        }

        tableBody.appendChild(row);
    }
}


loadDashboard();
