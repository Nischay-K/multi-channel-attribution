// App.js for growth dashboard AttributeX
document.addEventListener('DOMContentLoaded', () => {
    // 1. Check if window.marketingData is available
    if (!window.marketingData) {
        console.error("Marketing data not loaded! Make sure data.js is included.");
        return;
    }
    
    const data = window.marketingData;
    
    // Globals for Charts
    let channelSummaryChart = null;
    let segmentChart = null;
    let cohortChart = null;
    let attributionComparisonChart = null;
    let journeyLengthsChart = null;
    let optimizerChart = null;
    
    // Navigation / Tab Switcher
    const navItems = document.querySelectorAll('.nav-item');
    const tabPanes = document.querySelectorAll('.tab-pane');
    
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            
            // Remove active classes
            navItems.forEach(n => n.classList.remove('active'));
            tabPanes.forEach(t => t.classList.remove('active'));
            
            // Add active class to clicked menu
            item.classList.add('active');
            
            // Show corresponding tab content
            const tabId = item.getAttribute('data-tab');
            document.getElementById(`${tabId}-tab`).classList.add('active');
            
            // Trigger charts update if needed (some charts might need resizing/rendering when tab is shown)
            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
            }, 100);
        });
    });
    
    // Formatters
    const formatCurrency = (val) => {
        return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(val);
    };
    
    const formatCurrencyDec = (val) => {
        return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(val);
    };
    
    const formatNumber = (val) => {
        return new Intl.NumberFormat('en-US').format(Math.round(val));
    };
    
    // ====================================================================
    // TAB: OVERVIEW
    // ====================================================================
    
    function initOverview() {
        // Calculate Totals for KPIs
        const channels = data.channel_summary;
        const segments = data.segment_summary;
        const cohorts = data.cohort_summary;
        const attribution = data.attribution_summary;
        
        let totalSpend = 0;
        let totalConversions = 2500; // Fixed overall converted customer count
        let totalRevenue = 0;
        
        channels.forEach(c => {
            totalSpend += c.total_spend;
        });
        
        // Find total revenue from direct/organic conversions too
        // Sum of conversions revenue for Last Touch (all models sum up to total revenue)
        const lastTouchSummary = attribution.filter(a => a.model === 'Last Touch');
        lastTouchSummary.forEach(a => {
            totalRevenue += a.revenue;
        });
        
        const blendedROAS = totalSpend > 0 ? (totalRevenue / totalSpend) : 0;
        const blendedCAC = totalSpend / totalConversions;
        
        // Compute LTV ratio
        let weightedLtvSum = 0;
        let customerSum = 0;
        segments.forEach(s => {
            weightedLtvSum += s.average_ltv * s.customer_count;
            customerSum += s.customer_count;
        });
        const avgLTV = customerSum > 0 ? (weightedLtvSum / customerSum) : 0;
        const ltvToCac = blendedCAC > 0 ? (avgLTV / blendedCAC) : 0;
        
        // Total clicks and impressions for CVR & CTR
        let totalClicks = 0;
        let totalImpressions = 0;
        channels.forEach(c => {
            totalClicks += c.total_clicks;
            totalImpressions += c.total_impressions;
        });
        const blendedCVR = (totalConversions / totalClicks) * 100;
        
        // Populate KPI Cards
        document.getElementById('kpi-spend').innerText = formatCurrency(totalSpend);
        document.getElementById('kpi-revenue').innerText = formatCurrency(totalRevenue);
        document.getElementById('kpi-roas').innerText = blendedROAS.toFixed(2) + 'x';
        document.getElementById('kpi-conversions').innerText = formatNumber(totalConversions);
        document.getElementById('kpi-conv-rate').innerText = blendedCVR.toFixed(2) + '% Click-to-Conv';
        document.getElementById('kpi-cac').innerText = formatCurrencyDec(blendedCAC);
        document.getElementById('kpi-ltv-ratio').innerText = ltvToCac.toFixed(1) + 'x';
        document.getElementById('kpi-avg-ltv').innerText = `Avg LTV: ${formatCurrency(avgLTV)}`;
        
        // Render Channel Performance Overview Chart
        // Double-axes chart: Bars for Spend, line/points for conversions (Last Touch)
        const channelNames = channels.map(c => c.channel);
        const channelSpends = channels.map(c => c.total_spend);
        const channelConvs = lastTouchSummary.map(c => {
            // align names
            const match = lastTouchSummary.find(x => x.channel === c.channel);
            return match ? match.conversions : 0;
        });
        
        const ctxChannel = document.getElementById('channelSummaryChart').getContext('2d');
        channelSummaryChart = new Chart(ctxChannel, {
            type: 'bar',
            data: {
                labels: channelNames,
                datasets: [
                    {
                        label: 'Spend ($)',
                        data: channelSpends,
                        backgroundColor: '#f43f5e', // rose-500
                        borderRadius: 6,
                        yAxisID: 'ySpend',
                        order: 2
                    },
                    {
                        label: 'Conversions (Last Touch)',
                        data: channelConvs,
                        borderColor: '#6366f1', // indigo-500
                        backgroundColor: '#6366f1',
                        borderWidth: 3,
                        pointRadius: 4,
                        type: 'line',
                        yAxisID: 'yConvs',
                        order: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8' }
                    },
                    ySpend: {
                        position: 'left',
                        grid: { color: '#334155' },
                        ticks: {
                            color: '#94a3b8',
                            callback: value => '$' + value / 1000 + 'k'
                        },
                        title: { display: true, text: 'Spend ($)', color: '#94a3b8' }
                    },
                    yConvs: {
                        position: 'right',
                        grid: { display: false },
                        ticks: { color: '#94a3b8' },
                        title: { display: true, text: 'Conversions Count', color: '#94a3b8' }
                    }
                }
            }
        });
        
        // Render Segment Chart (Doughnut)
        const segLabels = segments.map(s => s.customer_segment);
        const segRevenue = segments.map(s => s.total_ltv_contribution);
        
        const ctxSegment = document.getElementById('segmentChart').getContext('2d');
        segmentChart = new Chart(ctxSegment, {
            type: 'doughnut',
            data: {
                labels: segLabels,
                datasets: [{
                    data: segRevenue,
                    backgroundColor: ['#10b981', '#3b82f6', '#f59e0b'], // emerald, blue, amber
                    borderColor: '#1e293b',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
                    }
                }
            }
        });
        
        // Render Cohort Growth (Bar & Line Chart)
        const cohortLabels = cohorts.map(c => c.cohort.replace(' (Cohort)', ''));
        const cohortConvs = cohorts.map(c => c.new_customers);
        const cohortLtv = cohorts.map(c => c.total_cohort_value);
        
        const ctxCohort = document.getElementById('cohortChart').getContext('2d');
        cohortChart = new Chart(ctxCohort, {
            type: 'bar',
            data: {
                labels: cohortLabels,
                datasets: [
                    {
                        label: 'New Customers',
                        data: cohortConvs,
                        backgroundColor: '#8b5cf6', // violet-500
                        borderRadius: 6,
                        yAxisID: 'yCount'
                    },
                    {
                        label: 'Cohort LTV ($)',
                        data: cohortLtv,
                        borderColor: '#10b981', // emerald-500
                        backgroundColor: '#10b981',
                        borderWidth: 2,
                        type: 'line',
                        yAxisID: 'yLtv'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: '#94a3b8' }
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8' }
                    },
                    yCount: {
                        position: 'left',
                        grid: { color: '#334155' },
                        ticks: { color: '#94a3b8' },
                        title: { display: true, text: 'Acquisition Vol', color: '#94a3b8' }
                    },
                    yLtv: {
                        position: 'right',
                        grid: { display: false },
                        ticks: {
                            color: '#94a3b8',
                            callback: value => '$' + value / 1000 + 'k'
                        },
                        title: { display: true, text: 'Total Lifetime Value', color: '#94a3b8' }
                    }
                }
            }
        });
    }
    
    // ====================================================================
    // TAB: ATTRIBUTION MODELS COMPARISON
    // ====================================================================
    
    const metricSelect = document.getElementById('attribution-metric-select');
    
    metricSelect.addEventListener('change', () => {
        updateAttributionChart();
    });
    
    function initAttribution() {
        // Build the side-by-side Table Matrix
        const matrixBody = document.querySelector('#attribution-matrix-table tbody');
        matrixBody.innerHTML = '';
        
        // Sort data by channel, then model
        const attribution = [...data.attribution_summary];
        attribution.sort((a, b) => a.channel.localeCompare(b.channel) || a.model.localeCompare(b.model));
        
        attribution.forEach(row => {
            const tr = document.createElement('tr');
            
            // Format spend and CAC/ROAS nicely
            let spendStr = formatCurrency(row.spend);
            let roasStr = row.spend > 0 ? row.roas.toFixed(2) + 'x' : 'N/A';
            let cacStr = row.spend > 0 ? formatCurrencyDec(row.cac) : 'N/A';
            
            if (row.channel === 'Direct' || row.channel === 'Organic Search') {
                spendStr = '$0';
                roasStr = 'N/A (Organic)';
                cacStr = 'N/A (Organic)';
            }
            
            tr.innerHTML = `
                <td style="font-weight:600; color:var(--text-primary);">${row.channel}</td>
                <td><span class="badge" style="background-color:rgba(99,102,241,0.08); color:var(--color-indigo);">${row.model}</span></td>
                <td>${formatNumber(row.conversions)}</td>
                <td>${formatCurrency(row.revenue)}</td>
                <td>${spendStr}</td>
                <td style="font-weight:600; color:${row.spend > 0 ? 'var(--color-emerald)' : 'var(--text-muted)'}">${roasStr}</td>
                <td>${cacStr}</td>
            `;
            matrixBody.appendChild(tr);
        });
        
        // Load comparison chart
        updateAttributionChart();
    }
    
    function updateAttributionChart() {
        const metric = metricSelect.value; // 'conversions' or 'revenue'
        const attribution = data.attribution_summary;
        
        const models = ['First Touch', 'Last Touch', 'Linear', 'Time Decay', 'U-Shaped', 'Markov Chain'];
        const channels = sortedUniqueChannels();
        
        // Set chart title
        document.getElementById('attribution-chart-title').innerText = `Attribution Model Comparison: ${metric.charAt(0).toUpperCase() + metric.slice(1)}`;
        
        // Prepare datasets for Chart.js
        const modelColors = {
            'First Touch': '#f43f5e', // rose
            'Last Touch': '#3b82f6',  // blue
            'Linear': '#f59e0b',      // amber
            'Time Decay': '#10b981',   // emerald
            'U-Shaped': '#a855f7',     // purple
            'Markov Chain': '#6366f1'  // indigo (glowing)
        };
        
        const datasets = models.map(model => {
            const modelData = channels.map(chan => {
                const match = attribution.find(a => a.channel === chan && a.model === model);
                return match ? match[metric] : 0;
            });
            
            return {
                label: model,
                data: modelData,
                backgroundColor: modelColors[model],
                borderRadius: 4,
                borderWidth: 0
            };
        });
        
        // Setup legend pills in DOM
        const legendDiv = document.getElementById('attribution-chart-legend');
        legendDiv.innerHTML = '';
        models.forEach(model => {
            const pill = document.createElement('div');
            pill.className = 'legend-pill';
            pill.innerHTML = `
                <span class="legend-color" style="background-color:${modelColors[model]}"></span>
                <span>${model}</span>
            `;
            legendDiv.appendChild(pill);
        });
        
        if (attributionComparisonChart) {
            attributionComparisonChart.destroy();
        }
        
        const ctxAttr = document.getElementById('attributionComparisonChart').getContext('2d');
        attributionComparisonChart = new Chart(ctxAttr, {
            type: 'bar',
            data: {
                labels: channels,
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false } // custom legend shown in DOM
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8' }
                    },
                    y: {
                        grid: { color: '#334155' },
                        ticks: {
                            color: '#94a3b8',
                            callback: value => metric === 'revenue' ? formatCurrency(value) : formatNumber(value)
                        }
                    }
                }
            }
        });
    }
    
    function sortedUniqueChannels() {
        const channels = new Set();
        data.attribution_summary.forEach(a => channels.add(a.channel));
        return sortedChannelsList(Array.from(channels));
    }
    
    // Sort channels so paid are together and organic/direct are last
    function sortedChannelsList(arr) {
        const order = ['Paid Search', 'Paid Social', 'Email', 'Referral', 'Organic Search', 'Direct'];
        return arr.sort((a, b) => {
            let idxA = order.indexOf(a);
            let idxB = order.indexOf(b);
            idxA = idxA === -1 ? 99 : idxA;
            idxB = idxB === -1 ? 99 : idxB;
            return idxA - idxB;
        });
    }
    
    // ====================================================================
    // TAB: CUSTOMER JOURNEYS & PATHS
    // ====================================================================
    
    function initJourneys() {
        // 1. Path length distribution doughnut chart
        const pathLengths = data.journey_lengths;
        const lengthLabels = pathLengths.map(l => `Length ${l.path_length}`);
        const lengthCounts = pathLengths.map(l => l.total_journeys);
        
        const ctxLength = document.getElementById('journeyLengthsChart').getContext('2d');
        if (journeyLengthsChart) {
            journeyLengthsChart.destroy();
        }
        journeyLengthsChart = new Chart(ctxLength, {
            type: 'doughnut',
            data: {
                labels: lengthLabels,
                datasets: [{
                    data: lengthCounts,
                    backgroundColor: ['#6366f1', '#8b5cf6', '#a855f7', '#ec4899', '#f43f5e'],
                    borderColor: '#1e293b',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: '#94a3b8' }
                    }
                }
            }
        });
        
        // 2. High-Impact Paths List
        const pathsList = document.getElementById('top-paths-list');
        pathsList.innerHTML = '';
        
        const topPaths = data.top_paths;
        
        topPaths.forEach(pathRow => {
            const rowDiv = document.createElement('div');
            rowDiv.className = 'journey-path-row';
            
            // Build the flow step chips
            const steps = pathRow.path_flow.split(' -> ');
            let flowHtml = '';
            
            steps.forEach((step, idx) => {
                let stepClass = 'step-direct';
                if (step === 'Paid Search') stepClass = 'step-paid-search';
                else if (step === 'Paid Social') stepClass = 'step-paid-social';
                else if (step === 'Email') stepClass = 'step-email';
                else if (step === 'Organic Search') stepClass = 'step-organic-search';
                else if (step === 'Referral') stepClass = 'step-referral';
                
                flowHtml += `<span class="path-step ${stepClass}">${step}</span>`;
                if (idx < steps.length - 1) {
                    flowHtml += `<i class="fa-solid fa-arrow-right path-arrow"></i>`;
                }
            });
            
            // Add statistics
            rowDiv.innerHTML = `
                <div class="journey-flow">
                    ${flowHtml}
                </div>
                <div class="path-stats">
                    <div class="path-stat">
                        <strong>${formatNumber(pathRow.conversions)}</strong>
                        <span>Convs</span>
                    </div>
                    <div class="path-stat">
                        <strong>${formatCurrency(pathRow.total_revenue)}</strong>
                        <span>Rev</span>
                    </div>
                    <div class="path-stat">
                        <strong>${formatCurrency(pathRow.avg_order_value)}</strong>
                        <span>AOV</span>
                    </div>
                </div>
            `;
            
            pathsList.appendChild(rowDiv);
        });
    }
    
    // ====================================================================
    // TAB: BUDGET OPTIMIZER
    // ====================================================================
    
    const budgetSlider = document.getElementById('optimizer-budget-range');
    const budgetValText = document.getElementById('optimizer-budget-val');
    const optModelSelect = document.getElementById('optimizer-model-select');
    
    budgetSlider.addEventListener('input', (e) => {
        const val = parseInt(e.target.value);
        budgetValText.innerText = formatCurrency(val);
        runOptimization();
    });
    
    optModelSelect.addEventListener('change', () => {
        runOptimization();
    });
    
    function initOptimizer() {
        // Trigger default run
        runOptimization();
    }
    
    function runOptimization() {
        const newBudget = parseInt(budgetSlider.value);
        const selectedModel = optModelSelect.value;
        const attribution = data.attribution_summary;
        
        // Filter paid channels only (spend > 0)
        const paidChannels = ['Paid Search', 'Paid Social', 'Email', 'Referral'];
        
        // Fetch current spends and revenues under the selected model
        const currentData = {};
        let totalCurrentSpend = 0;
        let totalCurrentRev = 0;
        
        paidChannels.forEach(chan => {
            const match = attribution.find(a => a.channel === chan && a.model === selectedModel);
            const spend = match ? match.spend : 0;
            const rev = match ? match.revenue : 0;
            
            currentData[chan] = { spend, rev, roas: spend > 0 ? (rev / spend) : 0 };
            totalCurrentSpend += spend;
            totalCurrentRev += rev;
        });
        
        // Optimization Algorithm:
        // Allocate budget B proportionally to the Attributed Revenue under that model.
        // Formula: NewSpend_c = B * (Revenue_c / Total_Revenue_of_Paid)
        // If Total Revenue = 0, distribute equally.
        const optimizedSpends = {};
        let sumOptimizedSpends = 0;
        
        paidChannels.forEach(chan => {
            const revShare = totalCurrentRev > 0 ? (currentData[chan].rev / totalCurrentRev) : 0.25;
            let optSpend = newBudget * revShare;
            
            // Round it nicely
            optSpend = Math.round(optSpend);
            optimizedSpends[chan] = optSpend;
            sumOptimizedSpends += optSpend;
        });
        
        // Adjust for rounding differences to match budget exactly
        const diff = newBudget - sumOptimizedSpends;
        if (diff !== 0 && paidChannels.length > 0) {
            optimizedSpends[paidChannels[0]] += diff;
        }
        
        // Compute projected revenue under optimized spend:
        // ProjectedRev_c = NewSpend_c * CurrentROAS_c
        let totalProjectedRev = 0;
        paidChannels.forEach(chan => {
            const projRev = optimizedSpends[chan] * currentData[chan].roas;
            totalProjectedRev += projRev;
        });
        
        // Calculate lift compared to what the same budget would yield with current allocation:
        // If we spent B using the current channel splits:
        // Current blended ROAS = totalCurrentRev / totalCurrentSpend
        const currentBlendedROAS = totalCurrentSpend > 0 ? (totalCurrentRev / totalCurrentSpend) : 0;
        const baselineProjectedRev = newBudget * currentBlendedROAS;
        const revenueLiftPct = baselineProjectedRev > 0 ? ((totalProjectedRev - baselineProjectedRev) / baselineProjectedRev) * 100 : 0;
        
        // Populate Lift badge
        const liftBadge = document.getElementById('optimizer-revenue-lift');
        liftBadge.innerText = `${revenueLiftPct >= 0 ? '+' : ''}${revenueLiftPct.toFixed(1)}% projected revenue lift`;
        if (revenueLiftPct >= 0) {
            liftBadge.className = 'badge positive';
        } else {
            liftBadge.className = 'badge';
        }
        
        // Render Optimizer Table
        const tbody = document.querySelector('#optimizer-table tbody');
        tbody.innerHTML = '';
        
        paidChannels.forEach(chan => {
            const curSpend = currentData[chan].spend;
            const curPct = totalCurrentSpend > 0 ? (curSpend / totalCurrentSpend * 100) : 0;
            const optSpend = optimizedSpends[chan];
            const optPct = (optSpend / newBudget * 100);
            
            const spendShift = optSpend - curSpend;
            const shiftClass = spendShift >= 0 ? 'shift-pos' : 'shift-neg';
            const shiftStr = spendShift >= 0 ? `+${formatCurrency(spendShift)}` : `-${formatCurrency(Math.abs(spendShift))}`;
            const pctShift = optPct - curPct;
            
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td style="font-weight:600; color:var(--text-primary);">${chan}</td>
                <td>${formatCurrency(curSpend)}</td>
                <td>${curPct.toFixed(1)}%</td>
                <td style="font-weight:600; color:var(--text-primary);">${formatCurrency(optSpend)}</td>
                <td>${optPct.toFixed(1)}%</td>
                <td class="${shiftClass}">${shiftStr} (${pctShift >= 0 ? '+' : ''}${pctShift.toFixed(1)}%)</td>
                <td>${currentData[chan].roas.toFixed(2)}x</td>
                <td style="font-weight:600; color:var(--color-indigo);">${formatCurrency(optSpend * currentData[chan].roas)}</td>
            `;
            tbody.appendChild(tr);
        });
        
        // Update totals in tfoot
        document.getElementById('opt-total-cur-spend').innerText = formatCurrency(totalCurrentSpend);
        document.getElementById('opt-total-opt-spend').innerText = formatCurrency(newBudget);
        
        const totalShift = newBudget - totalCurrentSpend;
        const totalShiftStr = totalShift >= 0 ? `+${formatCurrency(totalShift)}` : `-${formatCurrency(Math.abs(totalShift))}`;
        document.getElementById('opt-total-shift').innerText = totalShiftStr;
        document.getElementById('opt-total-shift').className = totalShift >= 0 ? 'shift-pos' : 'shift-neg';
        
        const projBlendedROAS = newBudget > 0 ? (totalProjectedRev / newBudget) : 0;
        document.getElementById('opt-blended-roas').innerText = projBlendedROAS.toFixed(2) + 'x';
        document.getElementById('opt-total-projected-rev').innerText = formatCurrency(totalProjectedRev);
        
        // Render Spend Comparison Chart
        const chartLabels = paidChannels;
        const currentSpends = paidChannels.map(c => currentData[c].spend);
        const optSpends = paidChannels.map(c => optimizedSpends[c]);
        
        if (optimizerChart) {
            optimizerChart.destroy();
        }
        
        const ctxOpt = document.getElementById('optimizerChart').getContext('2d');
        optimizerChart = new Chart(ctxOpt, {
            type: 'bar',
            data: {
                labels: chartLabels,
                datasets: [
                    {
                        label: 'Current Spend ($)',
                        data: currentSpends,
                        backgroundColor: '#f43f5e', // rose
                        borderRadius: 4
                    },
                    {
                        label: 'Optimized Spend ($)',
                        data: optSpends,
                        backgroundColor: '#10b981', // emerald
                        borderRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: '#94a3b8' }
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94a3b8' }
                    },
                    y: {
                        grid: { color: '#334155' },
                        ticks: {
                            color: '#94a3b8',
                            callback: value => '$' + value / 1000 + 'k'
                        }
                    }
                }
            }
        });
    }
    
    // ====================================================================
    // TAB: CAMPAIGNS MATRIX
    // ====================================================================
    
    function initCampaignsMatrix() {
        const matrixBody = document.querySelector('#campaigns-matrix-table tbody');
        matrixBody.innerHTML = '';
        
        const campaigns = data.campaigns_summary;
        // Sort campaigns by spend descending
        campaigns.sort((a, b) => b.spend - a.spend);
        
        campaigns.forEach(camp => {
            const tr = document.createElement('tr');
            
            const ctrStr = camp.ctr_percentage.toFixed(2) + '%';
            const cpcStr = formatCurrencyDec(camp.spend / camp.clicks);
            
            const roasStr = camp.last_touch_roas.toFixed(2) + 'x';
            const cacStr = formatCurrencyDec(camp.last_touch_cac);
            
            tr.innerHTML = `
                <td style="font-weight:600; color:var(--text-primary);">${camp.campaign_name.replace(/_/g, ' ')}</td>
                <td><span class="badge" style="background-color:rgba(255,255,255,0.03); color:var(--text-secondary);">${camp.channel}</span></td>
                <td>${formatCurrency(camp.spend)}</td>
                <td>${formatNumber(camp.clicks)}</td>
                <td>${ctrStr}</td>
                <td>${cpcStr}</td>
                <td>${formatNumber(camp.last_touch_conversions)}</td>
                <td>${formatCurrency(camp.last_touch_revenue)}</td>
                <td style="font-weight:600; color:var(--color-emerald);">${roasStr}</td>
                <td>${cacStr}</td>
            `;
            matrixBody.appendChild(tr);
        });
    }
    
    // ====================================================================
    // INITIALIZATION RUNNER
    // ====================================================================
    initOverview();
    initAttribution();
    initJourneys();
    initOptimizer();
    initCampaignsMatrix();
});
