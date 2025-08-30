// Starter animation logic
window.addEventListener("load", () => {
    setTimeout(() => {
        const starter = document.getElementById("starter-screen");
        starter.style.opacity = "0";
        setTimeout(() => {
            starter.style.display = "none";
            document.getElementById("main-content").style.display = "block";
        }, 500);
    }, 5000);
});

const ownerNames = [
    "Divij Wadhwa", "divij wadhwa", "Shagun Tyagi", "Tushar Mittal", "Yavanika Sharma", "Ankit Rakhecha",
    "Gourav Rathi", "Vivek Mishra", "Praneet Vajpayee", "Manisha Mehani", "Satish Valla", "Dr. Ashvini Jakhar",
    "Siddhartha Agarwal", "Narinder Kakkar", "Richa Malhan", "Dheeraj Karki", "Pulkit Garg", "Sai Anusha",
    "Riya Mandhan", "Kuldeep Thakran", "Kshitij Magre", "Saurabh Jain", "Lokesh Marwah", "Nazrul Islam",
    "Durgesh Kumawat", "Shaikh Faraz Quamar", "Vishal Labh", "Nikhil Patle", "Noyal Saharan", "Sushma Chauhan",
    "Siddharth Sharma", "Prabhmeet Kaur", "Nikhil Sharma", "Kumar Anshuman", "Rishikesh Tiwari", "Ankur Malviya",
    "Tarun Ramesh", "Rudra Tamrakar", "Rahul Pant", "Rohan Baisoya", "Bhupinder Singh", "Falguni Ghosh",
];

const inputField = document.getElementById("user-input");
const inputWrapper = document.getElementById("input-wrapper");

// Suggestion box
const suggestionBox = document.createElement("div");
suggestionBox.id = "suggestions";
suggestionBox.style.position = "absolute";
suggestionBox.style.marginTop = "90px"
suggestionBox.style.backgroundColor = "#fff";
suggestionBox.style.borderTop = "none"
suggestionBox.style.width = "58%";
suggestionBox.style.zIndex = 1000;
suggestionBox.style.maxHeight = "150px";
suggestionBox.style.overflowY = "auto";
suggestionBox.style.display = "none";
inputWrapper.appendChild(suggestionBox);

inputField.addEventListener("input", () => {
    const value = inputField.value.toLowerCase().trim();
    suggestionBox.innerHTML = "";

    if (!value) {
        suggestionBox.style.display = "none";
        return;
    }

    const matches = ownerNames.filter(name => name.toLowerCase().startsWith(value));
    if (matches.length === 0) {
        suggestionBox.style.display = "none";
        return;
    }

    matches.forEach(match => {
        const item = document.createElement("div");
        item.textContent = match;
        item.style.padding = "8px";
        item.style.cursor = "pointer";
        item.addEventListener("click", () => {
            inputField.value = match;
            suggestionBox.style.display = "none";
        });
        suggestionBox.appendChild(item);
    });

    suggestionBox.style.display = "block";
});

document.addEventListener("click", (e) => {
    if (!inputWrapper.contains(e.target)) {
        suggestionBox.style.display = "none";
    }
});

async function sendMessage() {
    const input = document.getElementById("user-input");
    const messages = document.getElementById("messages");
    const loader = document.getElementById("loader");
    const query = input.value.trim();

    if (!query) return;

    loader.style.display = "inline-block";

    const userMsg = document.createElement("div");
    userMsg.className = "user-message";
    userMsg.textContent = "You: " + query;
    messages.appendChild(userMsg);

    try {
        const res = await fetch("/query", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: query })
        });

        const data = await res.json();

        const botMsg = document.createElement("div");
        botMsg.className = "bot-message";

        // === PERFORMANCE REPORT ===
        if (data.status === "success" && data.performance !== undefined) {
            // ✅ Only bold text for performance
            botMsg.innerHTML = `<strong>📊 Performance for ${data.owner_name}: ${data.performance}%</strong><br><br>`;

            // --- Metrics Pie Chart ---
            if (data.metrics) {
                const metricsContainer = document.createElement("div");
                metricsContainer.className = "chart-container";
                metricsContainer.innerHTML = `<canvas id="metricsChart${Date.now()}"></canvas>`;
                botMsg.appendChild(metricsContainer);

                const totalDeals = data.total_deals || 100;
                const metricLabels = Object.keys(data.metrics);
                const metricValues = Object.values(data.metrics);

                // Remaining part to keep total black
                const totalUsed = metricValues.reduce((a, b) => a + b, 0);
                const remaining = totalDeals - totalUsed;

                // Unique color palette
                const colors = [
                    "#FF5733", "#33FF57", "#3357FF", "#F1C40F",
                    "#8E44AD", "#E67E22", "#2ECC71", "#1ABC9C",
                    "#E74C3C", "#9B59B6", "#3498DB", "#D35400"
                ];

                const ctx = metricsContainer.querySelector("canvas").getContext("2d");
                new Chart(ctx, {
                    type: "pie",
                    data: {
                        labels: [...metricLabels, "Remaining Deals"],
                        datasets: [{
                            data: [...metricValues, remaining],
                            backgroundColor: [...colors.slice(0, metricLabels.length), "#000000"]
                        }]
                    },
                    options: {
                        responsive: false,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { position: "top" }
                        }
                    }
                });

                // Force small size
                const chartCanvas = metricsContainer.querySelector("canvas");
                chartCanvas.width = 400;
                chartCanvas.height = 400;
            }

            // --- Deals with alerts in table ---
            if (data.deals && data.deals.length > 0) {
                const table = document.createElement("table");
                table.className = "deal-table";

                const headers = ["deal_id", "deal_name", "alerts", "last_note"];
                const thead = document.createElement("thead");
                const headerRow = document.createElement("tr");
                headers.forEach(h => {
                    const th = document.createElement("th");
                    th.textContent = h;
                    headerRow.appendChild(th);
                });
                thead.appendChild(headerRow);
                table.appendChild(thead);

                const tbody = document.createElement("tbody");
                data.deals.forEach(deal => {
                    const row = document.createElement("tr");
                    headers.forEach(h => {
                        const td = document.createElement("td");
                        td.textContent = deal[h] || "-";
                        row.appendChild(td);
                    });
                    tbody.appendChild(row);
                });
                table.appendChild(tbody);
                botMsg.appendChild(table);
            }

            // === DEAL LIST (non-performance intent) ===
        } else if (data.deals && Array.isArray(data.deals) && data.deals.length > 0) {
            const owner = data.owner || 'this owner';
            botMsg.innerHTML = `<strong>Found ${data.deals.length} deals of ${owner}:</strong><br><br>`;

            const table = document.createElement("table");
            table.className = "deal-table";

            const headers = Object.keys(data.deals[0]);
            const thead = document.createElement("thead");
            const headerRow = document.createElement("tr");
            headers.forEach(h => {
                const th = document.createElement("th");
                th.textContent = h;
                headerRow.appendChild(th);
            });
            thead.appendChild(headerRow);
            table.appendChild(thead);

            const tbody = document.createElement("tbody");
            data.deals.forEach(deal => {
                const row = document.createElement("tr");
                headers.forEach(h => {
                    const td = document.createElement("td");
                    td.textContent = deal[h] || "-";
                    row.appendChild(td);
                });
                tbody.appendChild(row);
            });
            table.appendChild(tbody);
            botMsg.appendChild(table);

            // === SUMMARY ===
        } else if (data.summary) {
            const summaryFormatted = data.summary.replace(/\n/g, "<br>");
            botMsg.innerHTML = `<strong>Summary:</strong><br><br>${summaryFormatted}`;

            // === ERROR ===
        } else if (data.error) {
            botMsg.innerHTML = `<strong>Error:</strong> ${data.error}`;

        } else {
            botMsg.textContent = "No data found.";
        }

        messages.appendChild(botMsg);
        input.value = "";
        messages.scrollTop = messages.scrollHeight;

    } catch (err) {
        const errorMsg = document.createElement("div");
        errorMsg.className = "bot-message";
        errorMsg.innerHTML = `<strong>Network Error:</strong> ${err.message}`;
        messages.appendChild(errorMsg);
    } finally {
        loader.style.display = "none";
    }
}


// CSV export helper
function downloadCSV(deals) {
    const headers = Object.keys(deals[0]);
    const rows = deals.map(deal => headers.map(h => JSON.stringify(deal[h] || "")).join(","));
    const csv = [headers.join(","), ...rows].join("\n");

    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "deals.csv";
    a.click();
    URL.revokeObjectURL(url);
}
