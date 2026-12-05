let categoryChart = null;
let riskChart = null;


async function loadEmails() {

    try {

        const response = await fetch("/api/emails");
        const emails = await response.json();

        const emailList = document.getElementById("emailList");

        emailList.innerHTML = "";

        if (emails.length === 0) {
            emailList.innerHTML = "<p>No emails found. Add your first email!</p>";
        }

        emails.forEach(email => {

            const phishingDetected = email.phishing_detected;

            // Limit email body preview to 150 characters
            const emailBody = (email.body || "").replace(/\s+/g, " ").trim();

            const emailPreview = emailBody.length > 150
                ? emailBody.substring(0, 150) + "..."
                : emailBody;

            const suspiciousURLs = email.suspicious_urls || [];
            const phishingReasons = email.phishing_reasons || [];

            let phishingHTML = "";

            if (phishingDetected) {

                phishingHTML = `
                    <div class="phishing-warning">

                        <h3 style="color:#dc2626;">
                            ⚠ Phishing URL Detected!
                        </h3>

                        <p><strong>Suspicious URLs:</strong></p>

                        ${suspiciousURLs.map(url => `
                            <p title="${escapeHTML(url)}"
                                style="overflow-wrap:anywhere;">
                                    ${escapeHTML(
                                        url.length > 100 ? url.substring(0, 100) + "..." : url
                                    )}
                            </p>
                        `).join("")}

                        <p><strong>Detection Reasons:</strong></p>

                        ${phishingReasons.map(reason => `
                            <p>⚠ ${escapeHTML(reason)}</p>
                        `).join("")}

                    </div>
                `;

            } else {

                phishingHTML = `
                    <p style="color:green;">
                        ✓ No suspicious URLs detected
                    </p>
                `;

            }

            let riskColor = "#16a34a";

            if (email.risk_level === "High") {
                riskColor = "#dc2626";
            } else if (email.risk_level === "Medium") {
                riskColor = "#d97706";
            }

            emailList.innerHTML += `

                <div class="email-item">

                    <h3>${escapeHTML(email.subject)}</h3>

                    <p>From: ${escapeHTML(email.sender)}</p>

                    <p>${escapeHTML(emailPreview)}</p>

                    <span class="badge">
                        ${escapeHTML(email.category)}
                    </span>

                    <span class="badge"
                        style="background:${riskColor}; color:white;">
                        Risk: ${escapeHTML(email.risk_level)}
                    </span>

                    <p>
                        <strong>ML Confidence:</strong>
                        ${email.confidence !== undefined && email.confidence !== null
                            ? Number(email.confidence).toFixed(2) + "%"
                            : "Not available"}
                    </p>

                    ${phishingHTML}

                </div>

            `;

        });

        loadStats();

    } catch (error) {

        console.error("Email loading error:", error);

    }
}


async function loadStats() {

    try {

        const response = await fetch("/api/stats");
        const stats = await response.json();

        document.getElementById("totalEmails").innerText =
            stats.total_emails;

        document.getElementById("safeEmails").innerText =
            stats.safe_emails;

        document.getElementById("suspiciousEmails").innerText =
            stats.suspicious_emails;

        updateCharts(stats);

    } catch (error) {

        console.error("Statistics loading error:", error);

    }
}


// UPDATE VISUAL ANALYTICS

function updateCharts(stats) {

    if (typeof Chart === "undefined") {
        console.error("Chart.js is not loaded.");
        return;
    }

    // CATEGORY DOUGHNUT CHART

    const categoryData = stats.categories;

    const categoryLabels = Object.keys(categoryData);
    const categoryValues = Object.values(categoryData);

    const categoryContext =
        document.getElementById("categoryChart");

    if (categoryContext) {

        if (categoryChart) {
            categoryChart.destroy();
        }

        categoryChart = new Chart(categoryContext, {

            type: "doughnut",

            data: {

                labels: categoryLabels,

                datasets: [{

                    data: categoryValues,

                    backgroundColor: [
                        "#2563eb",
                        "#dc2626",
                        "#d97706",
                        "#64748b"
                    ],

                    borderWidth: 2

                }]

            },

            options: {

                responsive: true,
                maintainAspectRatio: false,

                plugins: {

                    legend: {
                        position: "bottom"
                    }

                }

            }

        });

    }


    // RISK BAR CHART

    const riskData = stats.risk_distribution;

    const riskLabels = Object.keys(riskData);
    const riskValues = Object.values(riskData);

    const riskContext =
        document.getElementById("riskChart");

    if (riskContext) {

        if (riskChart) {
            riskChart.destroy();
        }

        riskChart = new Chart(riskContext, {

            type: "bar",

            data: {

                labels: riskLabels,

                datasets: [{

                    label: "Number of Emails",

                    data: riskValues,

                    backgroundColor: [
                        "#dc2626",
                        "#d97706",
                        "#16a34a"
                    ],

                    borderRadius: 8

                }]

            },

            options: {

                responsive: true,

                scales: {

                    y: {

                        beginAtZero: true,

                        ticks: {
                            precision: 0
                        }

                    }

                },

                plugins: {

                    legend: {
                        display: false
                    }

                }

            }

        });

    }

}


async function addEmail() {

    const sender = document.getElementById("sender").value.trim();
    const subject = document.getElementById("subject").value.trim();
    const body = document.getElementById("body").value.trim();

    if (!sender || !subject) {
        alert("Please enter sender and subject.");
        return;
    }

    try {

        const response = await fetch("/api/emails", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({ sender, subject, body })

        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Unable to save email.");
            return;
        }

        alert(
            result.message +
            "\nCategory: " + result.category +
            "\nRisk: " + result.risk_level +
            "\nPhishing detected: " + result.phishing_detected
        );

        document.getElementById("sender").value = "";
        document.getElementById("subject").value = "";
        document.getElementById("body").value = "";

        hideEmailForm();

        loadEmails();

    } catch (error) {

        alert("Unable to connect to the server.");

        console.error(error);

    }

}


function showEmailForm() {

    document.getElementById("emailForm").style.display = "block";

}


function hideEmailForm() {

    document.getElementById("emailForm").style.display = "none";

}


function escapeHTML(value) {

    return String(value).replace(/[&<>"']/g, char => ({

        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"

    })[char]);

}


async function checkFlood() {

    const response = await fetch("/api/flood-detection");

    const data = await response.json();

    const status = document.getElementById("floodStatus");

    const activity = data.activity;

    let alertHTML = "";

    if (data.flood_detected) {

        alertHTML = `
            <h3 style="color:red;">
                ⚠ Unusual Email Activity Detected!
            </h3>
        `;

        data.alerts.forEach(alert => {

            alertHTML += `<p>⚠ ${escapeHTML(alert)}</p>`;

        });

    } else {

        alertHTML = `
            <h3 style="color:green;">
                ✓ No Unusual Email Activity
            </h3>
        `;

    }

    status.innerHTML = `

        ${alertHTML}

        <div class="activity-stats">

            <p>Last 15 Minutes: <b>${activity.last_15_minutes}</b></p>

            <p>Last 1 Hour: <b>${activity.last_hour}</b></p>

            <p>Last 24 Hours: <b>${activity.last_24_hours}</b></p>

            <p>Historical Daily Average: <b>${activity.daily_average}</b></p>

        </div>

    `;

}


async function checkCampaigns() {

    const status = document.getElementById("campaignStatus");

    status.innerHTML = "Analysing emails...";

    try {

        const response = await fetch("/api/campaign-detection");

        const data = await response.json();

        let html = `

            <p>Emails Analysed:
            <b>${data.total_emails_analysed}</b></p>

            <p>Similar Email Pairs:
            <b>${data.campaigns_detected}</b></p>

            <br>

        `;

        if (data.campaigns_detected > 0) {

            html += `
                <h3 style="color:#dc2626;">
                    ⚠ Potential Similar Email Campaigns Detected
                </h3>
            `;

            data.campaigns.forEach(campaign => {

                html += `

                    <div class="email-item">

                        <h3>Potential Campaign Match</h3>

                        <p>Sender 1:
                        ${escapeHTML(campaign.sender1)}</p>

                        <p>Sender 2:
                        ${escapeHTML(campaign.sender2)}</p>

                        <p>Subject 1:
                        ${escapeHTML(campaign.subject1)}</p>

                        <p>Subject 2:
                        ${escapeHTML(campaign.subject2)}</p>

                        <p>
                        Content Similarity:
                        <b>${campaign.similarity}%</b>
                        </p>

                    </div>

                `;

            });

        } else {

            html += `
                <h3 style="color:green;">
                    ✓ No Similar Email Campaigns Found
                </h3>
            `;

        }

        status.innerHTML = html;

    } catch (error) {

        status.innerHTML =
            "Unable to analyse emails. Please try again.";

        console.error(error);

    }

}


checkFlood();
loadEmails();