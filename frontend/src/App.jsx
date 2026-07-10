import React, { useState, useEffect } from "react";

const API_BASE = "http://localhost:8000/api";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  
  // Navigation
  const [activeTab, setActiveTab] = useState("dashboard"); // dashboard, invoices, exceptions, logs
  
  // Data States
  const [stats, setStats] = useState({
    total_invoices: 0,
    processed: 0,
    pending: 0,
    failed: 0,
    duplicates: 0,
    average_confidence: 0,
    processing_time_sec: 0
  });
  const [invoices, setInvoices] = useState([]);
  const [exceptions, setExceptions] = useState([]);
  const [logs, setLogs] = useState([]);
  
  // Search & Filter States
  const [searchVendor, setSearchVendor] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [filterStartDate, setFilterStartDate] = useState("");
  const [filterEndDate, setFilterEndDate] = useState("");
  
  // Upload States
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  
  // Modals / Details
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [processingFilename, setProcessingFilename] = useState("");

  // Auto-refresh interval
  useEffect(() => {
    if (!token) return;
    fetchData();
    const interval = setInterval(() => {
      fetchData();
    }, 5000); // Poll every 5s for real-time status updates
    return () => clearInterval(interval);
  }, [token, activeTab, searchVendor, filterStatus, filterStartDate, filterEndDate]);

  const getHeaders = () => ({
    "Authorization": `Bearer ${token}`
  });

  const fetchData = async () => {
    try {
      // 1. Fetch Stats
      const statsRes = await fetch(`${API_BASE}/dashboard/stats`, { headers: getHeaders() });
      if (statsRes.status === 401) { handleLogout(); return; }
      const statsData = await statsRes.json();
      setStats(statsData);

      // 2. Fetch Invoices based on filter
      let invUrl = `${API_BASE}/invoices?`;
      if (searchVendor) invUrl += `vendor=${searchVendor}&`;
      if (filterStatus) invUrl += `status=${filterStatus}&`;
      if (filterStartDate) invUrl += `start_date=${filterStartDate}&`;
      if (filterEndDate) invUrl += `end_date=${filterEndDate}&`;
      
      const invRes = await fetch(invUrl, { headers: getHeaders() });
      const invData = await invRes.json();
      setInvoices(invData || []);

      // 3. Fetch Exceptions
      const excRes = await fetch(`${API_BASE}/exceptions`, { headers: getHeaders() });
      const excData = await excRes.json();
      setExceptions(excData || []);

      // 4. Fetch Logs
      const logsRes = await fetch(`${API_BASE}/logs?limit=50`, { headers: getHeaders() });
      const logsData = await logsRes.json();
      setLogs(logsData || []);
    } catch (err) {
      console.error("Error fetching dashboard data:", err);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError("");
    try {
      const formData = new FormData();
      formData.append("username", username);
      formData.append("password", password);

      const res = await fetch(`${API_BASE}/token`, {
        method: "POST",
        body: formData
      });

      if (!res.ok) {
        throw new Error("Invalid admin username or password.");
      }

      const data = await res.json();
      localStorage.setItem("token", data.access_token);
      setToken(data.access_token);
      setAuthError("");
    } catch (err) {
      setAuthError(err.message);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    setToken("");
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    setUploading(true);
    setUploadStatus(null);
    
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        headers: getHeaders(),
        body: formData
      });
      
      const result = await res.json();
      if (res.ok) {
        if (result.status === "Success") {
          setUploadStatus({ type: "success", msg: `Successfully processed! Transaction ID: ${result.erp_transaction_id}` });
        } else if (result.status === "Invalid") {
          setUploadStatus({ type: "warning", msg: `Validation failed: ${result.reason}` });
        } else {
          setUploadStatus({ type: "error", msg: `Processing failed: ${result.error || "Unknown error"}` });
        }
      } else {
        setUploadStatus({ type: "error", msg: result.detail || "Upload error." });
      }
      fetchData();
    } catch (err) {
      setUploadStatus({ type: "error", msg: "Server communication failure." });
    } finally {
      setUploading(false);
    }
  };

  const handleReprocess = async (filename) => {
    setProcessingFilename(filename);
    try {
      const res = await fetch(`${API_BASE}/reprocess?filename=${encodeURIComponent(filename)}`, {
        method: "POST",
        headers: getHeaders()
      });
      const result = await res.json();
      if (res.ok) {
        alert(result.status === "Success" ? "Reprocessing succeeded!" : `Reprocessing failed: ${result.reason || result.error}`);
      } else {
        alert(`Reprocessing error: ${result.detail}`);
      }
      fetchData();
    } catch (err) {
      alert("Failed to send reprocess command.");
    } finally {
      setProcessingFilename("");
    }
  };

  const downloadReport = (format) => {
    window.open(`${API_BASE}/reports/download?format=${format}&token=${token}`, "_blank");
  };

  if (!token) {
    return (
      <div style={{ display: "flex", minHeight: "100vh", alignItems: "center", justifyContent: "center", backgroundColor: "#0b0f19" }}>
        <div style={{ background: "#131a2e", border: "1px solid rgba(255, 255, 255, 0.08)", borderRadius: "12px", width: "400px", padding: "2.5rem", boxShadow: "0 10px 25px rgba(0,0,0,0.5)" }}>
          <div style={{ textAlign: "center", marginBottom: "2rem" }}>
            <span style={{ display: "inline-block", background: "linear-gradient(135deg, #8b5cf6 0%, #3b82f6 100%)", width: "45px", height: "45px", borderRadius: "10px", lineHeight: "45px", fontWeight: 800, fontSize: "1.5rem", color: "white", marginBottom: "1rem" }}>IA</span>
            <h2 style={{ fontSize: "1.5rem", fontWeight: 800 }}>Invoice Automation</h2>
            <p style={{ color: "#94a3b8", fontSize: "0.85rem", marginTop: "0.5rem" }}>Enter administrative credentials to log in.</p>
          </div>
          {authError && (
            <div style={{ backgroundColor: "rgba(239, 68, 68, 0.1)", border: "1px solid rgba(239, 68, 68, 0.2)", color: "#fca5a5", padding: "0.75rem", borderRadius: "6px", fontSize: "0.85rem", marginBottom: "1rem", textAlign: "center" }}>
              {authError}
            </div>
          )}
          <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
            <div className="form-group">
              <label>Username</label>
              <input type="text" className="form-input" required value={username} onChange={e => setUsername(e.target.value)} placeholder="e.g. admin" />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input type="password" className="form-input" required value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••" />
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: "100%", marginTop: "0.5rem" }}>Log In Securely</button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div>
          <div className="logo-container">
            <div className="logo-icon">IA</div>
            <div className="logo-text">INV-AUTO</div>
          </div>
          <nav className="nav-links">
            <div className={`nav-item ${activeTab === "dashboard" ? "active" : ""}`} onClick={() => setActiveTab("dashboard")}>
              <span>📊</span> Dashboard
            </div>
            <div className={`nav-item ${activeTab === "invoices" ? "active" : ""}`} onClick={() => setActiveTab("invoices")}>
              <span>📄</span> Invoices
            </div>
            <div className={`nav-item ${activeTab === "exceptions" ? "active" : ""}`} onClick={() => setActiveTab("exceptions")}>
              <span>⚠️</span> Exception Queue
            </div>
            <div className={`nav-item ${activeTab === "logs" ? "active" : ""}`} onClick={() => setActiveTab("logs")}>
              <span>💻</span> Process Logs
            </div>
          </nav>
        </div>
        
        <div>
          <div style={{ padding: "0.5rem 1rem", fontSize: "0.85rem", color: "#64748b" }}>
            User: <strong style={{ color: "#94a3b8" }}>admin</strong>
          </div>
          <div className="nav-item" onClick={handleLogout} style={{ color: "#ef4444", marginTop: "0.5rem" }}>
            <span>🚪</span> Log Out
          </div>
        </div>
      </aside>

      {/* Main Dashboard Space */}
      <main className="main-content">
        <header className="header">
          <div>
            <h1>
              {activeTab === "dashboard" && "Analytics Overview"}
              {activeTab === "invoices" && "Invoice Repository"}
              {activeTab === "exceptions" && "Exception Processing"}
              {activeTab === "logs" && "System Execution Logs"}
            </h1>
            <p style={{ color: "#94a3b8", fontSize: "0.9rem", marginTop: "0.25rem" }}>
              Monitoring AI Extraction and RPA Invoice Entries in ERP
            </p>
          </div>
          
          <div className="header-actions">
            <button className="btn btn-secondary" onClick={fetchData}>🔄 Refresh</button>
            <button className="btn btn-primary" onClick={() => document.getElementById("uploader-btn").click()}>
              📤 Upload Invoice (PDF)
            </button>
            <input type="file" id="uploader-btn" accept="application/pdf" style={{ display: "none" }} onChange={handleFileUpload} />
          </div>
        </header>

        {uploading && (
          <div className="alert-banner" style={{ backgroundColor: "rgba(59, 130, 246, 0.1)", borderColor: "rgba(59, 130, 246, 0.2)", color: "#93c5fd" }}>
            <span>⚡ Uploading and running OCR + LLM extraction pipeline. Please wait...</span>
          </div>
        )}

        {uploadStatus && (
          <div className="alert-banner" style={{ 
            backgroundColor: uploadStatus.type === "success" ? "rgba(16, 185, 129, 0.1)" : uploadStatus.type === "warning" ? "rgba(245, 158, 11, 0.1)" : "rgba(239, 68, 68, 0.1)",
            borderColor: uploadStatus.type === "success" ? "rgba(16, 185, 129, 0.2)" : uploadStatus.type === "warning" ? "rgba(245, 158, 11, 0.2)" : "rgba(239, 68, 68, 0.2)",
            color: uploadStatus.type === "success" ? "#6ee7b7" : uploadStatus.type === "warning" ? "#fde047" : "#fca5a5"
          }}>
            <span>{uploadStatus.msg}</span>
            <span className="alert-close" onClick={() => setUploadStatus(null)}>×</span>
          </div>
        )}

        {/* Dashboard Tab */}
        {activeTab === "dashboard" && (
          <>
            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="kpi-label">Total Invoices</span>
                <span className="kpi-value">{stats.total_invoices}</span>
                <span style={{ color: "#94a3b8", fontSize: "0.8rem" }}>Logs & Records Combined</span>
              </div>
              <div className="kpi-card">
                <span className="kpi-label">ERP Processed</span>
                <span className="kpi-value" style={{ color: "#34d399" }}>{stats.processed}</span>
                <span className="kpi-change positive">✓ Completed RPA Entries</span>
              </div>
              <div className="kpi-card">
                <span className="kpi-label">Pending</span>
                <span className="kpi-value" style={{ color: "#fbbf24" }}>{stats.pending}</span>
                <span className="kpi-change">⚙ Awaiting ERP Posting</span>
              </div>
              <div className="kpi-card">
                <span className="kpi-label">Failed / Exceptions</span>
                <span className="kpi-value" style={{ color: "#f87171" }}>{stats.failed}</span>
                <span className="kpi-change negative">⚠️ Verification Errors</span>
              </div>
              <div className="kpi-card">
                <span className="kpi-label">Avg AI Confidence</span>
                <span className="kpi-value">{stats.average_confidence}%</span>
                <span style={{ color: "#14b8a6", fontSize: "0.8rem" }}>OCR & LLM Extraction</span>
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: "2.5rem" }}>
              <div className="data-card">
                <div className="card-header">
                  <span className="card-title">Recent Invoices</span>
                  <span style={{ cursor: "pointer", color: "#8b5cf6", fontSize: "0.9rem" }} onClick={() => setActiveTab("invoices")}>View All</span>
                </div>
                <div className="table-wrapper">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Invoice Number</th>
                        <th>Vendor Name</th>
                        <th>Amount</th>
                        <th>Status</th>
                        <th>Confidence</th>
                      </tr>
                    </thead>
                    <tbody>
                      {invoices.slice(0, 5).map(inv => (
                        <tr key={inv.invoice_id} style={{ cursor: "pointer" }} onClick={() => setSelectedInvoice(inv)}>
                          <td><strong>{inv.invoice_number}</strong></td>
                          <td>{inv.vendor.vendor_name}</td>
                          <td>{inv.currency} {inv.amount.toFixed(2)}</td>
                          <td>
                            <span className={`badge badge-${inv.status.toLowerCase()}`}>
                              {inv.status}
                            </span>
                          </td>
                          <td>{inv.confidence}%</td>
                        </tr>
                      ))}
                      {invoices.length === 0 && (
                        <tr>
                          <td colSpan="5" style={{ textAlign: "center", color: "#64748b", padding: "2rem" }}>No invoices processed yet.</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="data-card" style={{ padding: "1.5rem" }}>
                <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem" }}>Exception Reporting</h3>
                <p style={{ color: "#94a3b8", fontSize: "0.85rem", marginBottom: "1.5rem" }}>
                  Download or export exception and validation logs in CSV, Excel, or PDF format.
                </p>
                <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                  <button className="btn btn-secondary" style={{ width: "100%", justifyContent: "space-between" }} onClick={() => downloadReport("csv")}>
                    <span>📄 Export CSV Report</span>
                    <span>⬇</span>
                  </button>
                  <button className="btn btn-secondary" style={{ width: "100%", justifyContent: "space-between" }} onClick={() => downloadReport("excel")}>
                    <span>📊 Export Excel Sheet</span>
                    <span>⬇</span>
                  </button>
                  <button className="btn btn-secondary" style={{ width: "100%", justifyContent: "space-between" }} onClick={() => downloadReport("pdf")}>
                    <span>📕 Export PDF Document</span>
                    <span>⬇</span>
                  </button>
                </div>
              </div>
            </div>
            
            <div className="data-card" style={{ marginTop: "2rem", padding: "1.5rem" }}>
              <div className="card-header" style={{ padding: 0, paddingBottom: "1rem", marginBottom: "1rem" }}>
                <span className="card-title">Live System Pipeline Console</span>
              </div>
              <div className="console-log">
                {logs.map(log => (
                  <div key={log.log_id} className="log-line">
                    <span className="log-time">[{new Date(log.timestamp).toLocaleTimeString()}]</span>
                    <span className="log-step">[{log.step}]</span>
                    <span className={`log-msg ${log.status === "Error" ? "log-status-error" : "log-status-success"}`}>
                      {log.message}
                    </span>
                  </div>
                ))}
                {logs.length === 0 && <div style={{ color: "#64748b" }}>Console idle. Awaiting operations.</div>}
              </div>
            </div>
          </>
        )}

        {/* Invoices Tab */}
        {activeTab === "invoices" && (
          <>
            <div className="controls-card">
              <div className="filters-grid">
                <div className="form-group">
                  <label>Search Vendor</label>
                  <input type="text" className="form-input" placeholder="e.g. Acme Corp" value={searchVendor} onChange={e => setSearchVendor(e.target.value)} />
                </div>
                <div className="form-group">
                  <label>Status</label>
                  <select className="form-input" value={filterStatus} onChange={e => setFilterStatus(e.target.value)}>
                    <option value="">All Statuses</option>
                    <option value="Processed">Processed</option>
                    <option value="Pending">Pending</option>
                    <option value="Failed">Failed</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>Start Date</label>
                  <input type="date" className="form-input" value={filterStartDate} onChange={e => setFilterStartDate(e.target.value)} />
                </div>
                <div className="form-group">
                  <label>End Date</label>
                  <input type="date" className="form-input" value={filterEndDate} onChange={e => setFilterEndDate(e.target.value)} />
                </div>
              </div>
            </div>

            <div className="data-card">
              <div className="table-wrapper">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Invoice ID</th>
                      <th>Invoice Number</th>
                      <th>Vendor Name</th>
                      <th>Invoice Date</th>
                      <th>Amount</th>
                      <th>Status</th>
                      <th>Confidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invoices.map(inv => (
                      <tr key={inv.invoice_id} style={{ cursor: "pointer" }} onClick={() => setSelectedInvoice(inv)}>
                        <td>#{inv.invoice_id}</td>
                        <td><strong>{inv.invoice_number}</strong></td>
                        <td>{inv.vendor.vendor_name}</td>
                        <td>{inv.invoice_date}</td>
                        <td>{inv.currency} {inv.amount.toFixed(2)}</td>
                        <td>
                          <span className={`badge badge-${inv.status.toLowerCase()}`}>
                            {inv.status}
                          </span>
                        </td>
                        <td>{inv.confidence}%</td>
                      </tr>
                    ))}
                    {invoices.length === 0 && (
                      <tr>
                        <td colSpan="7" style={{ textAlign: "center", color: "#64748b", padding: "3rem" }}>No matching invoices found.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* Exceptions Tab */}
        {activeTab === "exceptions" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: "2rem" }}>
            <div className="data-card">
              <div className="card-header">
                <span className="card-title">Failed Invoices & Verification Exceptions</span>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button className="btn btn-secondary" onClick={() => downloadReport("csv")}>Download CSV</button>
                  <button className="btn btn-secondary" onClick={() => downloadReport("excel")}>Download Excel</button>
                  <button className="btn btn-secondary" onClick={() => downloadReport("pdf")}>Download PDF</button>
                </div>
              </div>
              <div className="table-wrapper">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Exception ID</th>
                      <th>Invoice Ref</th>
                      <th>Reason</th>
                      <th>Logged Date</th>
                      <th>Reprocess Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {exceptions.map(exc => (
                      <tr key={exc.exception_id}>
                        <td>#{exc.exception_id}</td>
                        <td><strong>{exc.invoice_number || "Unreadable PDF"}</strong></td>
                        <td style={{ color: "#f87171" }}>{exc.reason}</td>
                        <td>{new Date(exc.created_at).toLocaleString()}</td>
                        <td>
                          {exc.invoice_number ? (
                            <button className="btn btn-secondary" style={{ padding: "0.4rem 0.8rem", fontSize: "0.8rem" }} disabled={processingFilename === exc.invoice_number} onClick={() => handleReprocess(`${exc.invoice_number}.pdf`)}>
                              {processingFilename === `${exc.invoice_number}.pdf` ? "Processing..." : "🔄 Retry"}
                            </button>
                          ) : (
                            <span style={{ color: "#64748b", fontSize: "0.8rem" }}>Cannot Reprocess</span>
                          )}
                        </td>
                      </tr>
                    ))}
                    {exceptions.length === 0 && (
                      <tr>
                        <td colSpan="5" style={{ textAlign: "center", color: "#64748b", padding: "3rem" }}>No exceptions found. System is clean!</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* System Logs Tab */}
        {activeTab === "logs" && (
          <div className="data-card" style={{ padding: "1.5rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
              <span className="card-title" style={{ fontSize: "1.25rem" }}>Detailed Trace Log Console</span>
              <button className="btn btn-secondary" onClick={fetchData}>Refresh Logs</button>
            </div>
            <div className="console-log" style={{ height: "550px" }}>
              {logs.map(log => (
                <div key={log.log_id} className="log-line">
                  <span className="log-time">[{new Date(log.timestamp).toLocaleString()}]</span>
                  <span className="log-step">[{log.step}]</span>
                  <span className={`log-msg ${log.status === "Error" ? "log-status-error" : "log-status-success"}`}>
                    {log.message}
                  </span>
                </div>
              ))}
              {logs.length === 0 && <div style={{ color: "#64748b" }}>No system execution logs loaded.</div>}
            </div>
          </div>
        )}
      </main>

      {/* Invoice Details Modal */}
      {selectedInvoice && (
        <div className="modal-overlay" onClick={() => setSelectedInvoice(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ fontSize: "1.25rem", fontWeight: 700 }}>Invoice Details</h2>
              <button className="modal-close" onClick={() => setSelectedInvoice(null)}>×</button>
            </div>
            <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div>
                <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>INVOICE NUMBER</label>
                <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>{selectedInvoice.invoice_number}</div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>VENDOR NAME</label>
                  <div>{selectedInvoice.vendor.vendor_name}</div>
                </div>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>INVOICE DATE</label>
                  <div>{selectedInvoice.invoice_date}</div>
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>TOTAL AMOUNT</label>
                  <div style={{ fontWeight: 600, color: "#34d399" }}>{selectedInvoice.currency} {selectedInvoice.amount.toFixed(2)}</div>
                </div>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>AI CONFIDENCE</label>
                  <div>{selectedInvoice.confidence}%</div>
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>STATUS</label>
                  <div>
                    <span className={`badge badge-${selectedInvoice.status.toLowerCase()}`}>
                      {selectedInvoice.status}
                    </span>
                  </div>
                </div>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>CREATED AT</label>
                  <div>{new Date(selectedInvoice.created_at).toLocaleString()}</div>
                </div>
              </div>
              {selectedInvoice.vendor.gst && (
                <div>
                  <label style={{ fontSize: "0.75rem", color: "#64748b", fontWeight: 600 }}>VENDOR TAX/GSTIN</label>
                  <div>{selectedInvoice.vendor.gst}</div>
                </div>
              )}
            </div>
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button className="btn btn-primary" onClick={() => setSelectedInvoice(null)}>Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
