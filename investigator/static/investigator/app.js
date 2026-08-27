document.addEventListener("DOMContentLoaded", () => {
    let network = null;
    const container = document.getElementById("mynetwork");
    
    // UI Elements
    const btnNetwork = document.getElementById("btn-full-network");
    const btnFraud = document.getElementById("btn-detect-fraud");
    const loadingOverlay = document.getElementById("loading-overlay");
    const errorOverlay = document.getElementById("error-overlay");
    const errorMessage = document.getElementById("error-message");
    const statusDot = document.querySelector(".dot");
    const statusText = document.getElementById("db-status");
    const fraudContainer = document.getElementById("fraud-alerts-container");
    const fraudList = document.getElementById("fraud-list");

    // Vis.js Graph Configuration
    const options = {
        nodes: {
            shape: "dot",
            size: 16,
            font: { color: "#ffffff", size: 12 },
            borderWidth: 2,
            shadow: true
        },
        edges: {
            width: 1.5,
            color: { color: "#666666", highlight: "#ffffff" },
            font: { color: "#aaaaaa", size: 10, align: "middle" },
            arrows: { to: { enabled: true, scaleFactor: 0.5 } },
            smooth: { type: "continuous" }
        },
        groups: {
            person: { color: { background: "#4CAF50", border: "#388E3C" } },
            account: { color: { background: "#2196F3", border: "#1976D2" } },
            fraudAccount: { color: { background: "#F44336", border: "#D32F2F" } }
        },
        physics: {
            stabilization: {
                iterations: 100,
                fit: true
            },
            barnesHut: {
                gravitationalConstant: -3000,
                centralGravity: 0.3,
                springLength: 95
            }
        },
        interaction: { hover: true, tooltipDelay: 200 }
    };

    /**
     * Show/Hide loading and error states
     */
    const showLoading = (show) => {
        if(show) loadingOverlay.classList.remove("hidden");
        else loadingOverlay.classList.add("hidden");
    };

    const showError = (message) => {
        showLoading(false);
        errorOverlay.classList.remove("hidden");
        errorMessage.innerText = message;
        statusDot.className = "dot error";
        statusText.innerHTML = `<span class="dot error"></span> Offline`;
    };

    const setOnline = () => {
        errorOverlay.classList.add("hidden");
        statusDot.className = "dot online";
        statusText.innerHTML = `<span class="dot online"></span> Connected to CognoDB`;
    };

    /**
     * Fetches the full network overview
     */
    const loadFullNetwork = async () => {
        showLoading(true);
        btnNetwork.classList.add("active");
        btnFraud.classList.remove("active");
        fraudContainer.classList.add("hidden");

        try {
            const response = await fetch('/api/network/');
            const data = await response.json();
            
            if (response.status !== 200) {
                throw new Error(data.error || "Failed to fetch data.");
            }

            setOnline();
            
            const graphData = {
                nodes: new vis.DataSet(data.nodes),
                edges: new vis.DataSet(data.edges)
            };
            
            if(network) network.destroy();
            network = new vis.Network(container, graphData, options);
            
            showLoading(false);
        } catch (error) {
            console.error("Error loading network:", error);
            showError(error.message);
        }
    };

    /**
     * Fetches Fraud Rings (Cycles)
     */
    const loadFraudRings = async () => {
        showLoading(true);
        btnNetwork.classList.remove("active");
        btnFraud.classList.add("active");
        
        try {
            const response = await fetch('/api/fraud_rings/');
            const result = await response.json();
            
            if (response.status !== 200) {
                throw new Error(result.error || "Failed to fetch data.");
            }

            setOnline();
            const rings = result.data || [];
            
            fraudList.innerHTML = '';
            fraudContainer.classList.remove("hidden");

            // Build sub-graph data safely using standard arrays
            const nodesDict = {};
            const edgesDict = {};
            
            if (rings.length === 0) {
                fraudList.innerHTML = '<li class="fraud-item" style="border-color: gray;">No fraud rings detected.</li>';
                if(network) network.destroy();
                showLoading(false);
                return;
            }

            rings.forEach((ring, idx) => {
                // Populate sidebar list
                const li = document.createElement("li");
                li.className = "fraud-item";
                li.innerHTML = `<strong>Ring #${idx + 1}</strong><br>Length: ${ring.cycle_length} accounts<br>Avg Amount: $${(ring.transfer_amounts.reduce((a,b)=>a+b)/ring.transfer_amounts.length).toFixed(2)}`;
                fraudList.appendChild(li);

                // Build objects to automatically deduplicate overlapping fraud rings
                for(let i=0; i<ring.account_chain.length; i++){
                    const accId = ring.account_chain[i];
                    nodesDict[accId] = { id: accId, label: accId, group: "fraudAccount" };
                    
                    if(i > 0) {
                        const prev = ring.account_chain[i-1];
                        edgesDict[`${prev}-${accId}`] = { id: `${prev}-${accId}`, from: prev, to: accId, color: { color: "#F44336" }, width: 2 };
                    }
                }
                // Close cycle loop (last to first)
                const last = ring.account_chain[ring.account_chain.length - 1];
                const first = ring.account_chain[0];
                edgesDict[`${last}-${first}`] = { id: `${last}-${first}`, from: last, to: first, color: { color: "#F44336" }, width: 2 };
            });

            if(network) network.destroy();
            network = new vis.Network(container, {
                nodes: new vis.DataSet(Object.values(nodesDict)), 
                edges: new vis.DataSet(Object.values(edgesDict))
            }, options);
            
            // Ensure graph zooms to fit all rings
            network.once("stabilizationIterationsDone", function() {
                network.fit();
            });
            
            showLoading(false);
        } catch (error) {
            console.error("Error loading fraud rings:", error);
            showError(error.message);
        }
    };

    // Event Listeners
    btnNetwork.addEventListener("click", loadFullNetwork);
    btnFraud.addEventListener("click", loadFraudRings);

    // Initial Load
    loadFullNetwork();
});
