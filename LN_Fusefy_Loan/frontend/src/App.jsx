import React, { useState, useEffect, useRef } from 'react';
import { 
  FileText, ShieldCheck, UserCheck, AlertTriangle, CheckCircle, XCircle, 
  Search, Upload, ArrowRight, BarChart2, Eye, ShieldAlert, Check, RefreshCw,
  FolderOpen, Landmark, Clock, Activity, HardDrive
} from 'lucide-react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, 
  ResponsiveContainer, PieChart, Pie, Cell 
} from 'recharts';
import './App.css';

export default function App() {
  const [activeTab, setActiveTab] = useState('applicant');
  
  // Applications state
  const [applications, setApplications] = useState([]);
  const [activeApp, setActiveApp] = useState(null);
  const [activeAppId, setActiveAppId] = useState(null);
  const [polling, setPolling] = useState(false);
  
  // Dashboard stats
  const [stats, setStats] = useState(null);
  
  // Ingest form state
  const [formData, setFormData] = useState({
    applicant_name: '',
    applicant_email: '',
    annual_income: '',
    loan_amount: '',
    loan_purpose: 'Personal Loan'
  });
  
  // Document states
  const [idFile, setIdFile] = useState(null);
  const [incomeFile, setIncomeFile] = useState(null);
  
  // Feedback states
  const [loading, setLoading] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  
  // Reviewer override state
  const [reviewForm, setReviewForm] = useState({
    action: 'APPROVE',
    reviewer_name: '',
    reasoning: ''
  });
  
  // Audit log filter
  const [logFilter, setLogFilter] = useState('');
  
  // Poll active application details
  useEffect(() => {
    let timer;
    if (polling && activeAppId) {
      const fetchAppStatus = async () => {
        try {
          const res = await fetch(`/api/applications/${activeAppId}`);
          if (res.ok) {
            const data = await res.json();
            setActiveApp(data);
            
            // Stop polling once decision is reached
            if (['APPROVED', 'REJECTED', 'HITL_REVIEW'].includes(data.status)) {
              setPolling(false);
              // Refresh lists
              fetchApplications();
              fetchStats();
            }
          }
        } catch (err) {
          console.error("Polling error", err);
          setPolling(false);
        }
      };
      
      timer = setInterval(fetchAppStatus, 2000);
    }
    return () => clearInterval(timer);
  }, [polling, activeAppId]);

  // Initial Fetches
  useEffect(() => {
    fetchApplications();
    fetchStats();
  }, []);

  const fetchApplications = async () => {
    try {
      const res = await fetch('/api/applications/');
      if (res.ok) {
        const data = await res.json();
        setApplications(data);
      }
    } catch (err) {
      console.error("Failed to fetch applications", err);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await fetch('/api/compliance/report');
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (err) {
      console.error("Failed to fetch compliance stats", err);
    }
  };

  // Form submission
  const handleCreateApplication = async (e) => {
    e.preventDefault();
    setLoading(true);
    setErrorMsg('');
    setSuccessMsg('');
    
    try {
      // 1. Create Application
      const appRes = await fetch('/api/applications/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          applicant_name: formData.applicant_name,
          applicant_email: formData.applicant_email,
          annual_income: parseFloat(formData.annual_income),
          loan_amount: parseFloat(formData.loan_amount),
          loan_purpose: formData.loan_purpose
        })
      });
      
      if (!appRes.ok) {
        const errData = await appRes.json();
        throw new Error(errData.detail || "Failed to create application.");
      }
      
      const appData = await appRes.json();
      const newAppId = appData.id;
      setActiveAppId(newAppId);
      setActiveApp(appData);

      // 2. Upload ID Proof if present
      if (idFile) {
        const idFormData = new FormData();
        idFormData.append('file_type', 'ID_PROOF');
        idFormData.append('file', idFile);
        
        const fileRes = await fetch(`/api/applications/${newAppId}/documents`, {
          method: 'POST',
          body: idFormData
        });
        if (!fileRes.ok) {
          const fileErr = await fileRes.json();
          throw new Error(`ID document upload failed: ${fileErr.detail}`);
        }
      }

      // 3. Upload Income Statement if present
      if (incomeFile) {
        const incFormData = new FormData();
        incFormData.append('file_type', 'INCOME_STATEMENT');
        incFormData.append('file', incomeFile);
        
        const fileRes = await fetch(`/api/applications/${newAppId}/documents`, {
          method: 'POST',
          body: incFormData
        });
        if (!fileRes.ok) {
          const fileErr = await fileRes.json();
          throw new Error(`Income statement upload failed: ${fileErr.detail}`);
        }
      }

      // 4. Trigger processing pipeline
      const processRes = await fetch(`/api/applications/${newAppId}/process`, {
        method: 'POST'
      });
      
      if (!processRes.ok) {
        throw new Error("Failed to start agent processing pipeline.");
      }
      
      setSuccessMsg("Application submitted successfully. Processing launched.");
      setPolling(true); // Start polling
      
      // Reset files & form
      setIdFile(null);
      setIncomeFile(null);
      setFormData({
        applicant_name: '',
        applicant_email: '',
        annual_income: '',
        loan_amount: '',
        loan_purpose: 'Personal Loan'
      });
      
    } catch (err) {
      setErrorMsg(err.message || "An unexpected error occurred.");
    } finally {
      setLoading(false);
    }
  };

  // Human Review Action
  const handleReviewOverride = async (e) => {
    e.preventDefault();
    if (!activeAppId) return;
    setLoading(true);
    setErrorMsg('');
    
    try {
      const res = await fetch(`/api/applications/${activeAppId}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(reviewForm)
      });
      
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Override submission failed.");
      }
      
      const updatedApp = await res.json();
      setActiveApp(updatedApp);
      
      // Clear review override fields
      setReviewForm({
        action: 'APPROVE',
        reviewer_name: '',
        reasoning: ''
      });
      
      setSuccessMsg("Manual override decision processed successfully.");
      fetchApplications();
      fetchStats();
      
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Pie chart colors
  const PIE_COLORS = [varColor('--color-success'), varColor('--color-error'), varColor('--color-warning')];
  function varColor(cssVar) {
    if (typeof window === 'undefined') return '#fff';
    return getComputedStyle(document.documentElement).getPropertyValue(cssVar).trim() || '#fff';
  }

  // Get aggregated agent outputs for visualization
  const getAgentNodeStatus = (agentName) => {
    if (!activeApp) return { status: 'RECEIVED', desc: 'Awaiting execution...', confidence: 0 };
    
    // Check in assessments list
    const assess = activeApp.assessments.find(a => a.agent_type === agentName);
    if (!assess) {
      if (activeApp.status === 'RECEIVED') {
        return { status: 'RECEIVED', desc: 'Awaiting pipeline startup...', confidence: 0 };
      }
      return { status: 'PROCESSING', desc: 'Running logic validation...', confidence: 0 };
    }
    
    return {
      status: assess.status === 'PASSED' ? 'PASSED' : (assess.status === 'FAILED' ? 'FAILED' : 'WARNING'),
      desc: assess.findings?.reason || 'Agent completed execution.',
      confidence: assess.confidence
    };
  };

  return (
    <div className="glass-container">
      {/* Header */}
      <header className="app-header">
        <div className="app-logo">
          <Landmark size={28} style={{ color: 'var(--accent-cyan)' }} />
          <span>FUSEFY LOAN</span>
          <span className="logo-dot"></span>
        </div>
        
        <nav className="app-tabs">
          <button 
            className={`tab-btn ${activeTab === 'applicant' ? 'active' : ''}`}
            onClick={() => { setActiveTab('applicant'); setErrorMsg(''); setSuccessMsg(''); }}
          >
            <UserCheck size={18} />
            Applicant Portal
          </button>
          <button 
            className={`tab-btn ${activeTab === 'reviewer' ? 'active' : ''}`}
            onClick={() => { 
              setActiveTab('reviewer'); 
              setErrorMsg(''); 
              setSuccessMsg('');
              // Pick first HITL application as active if exists
              const firstHitl = applications.find(a => a.status === 'HITL_REVIEW');
              if (firstHitl) {
                setActiveApp(firstHitl);
                setActiveAppId(firstHitl.id);
              } else if (applications.length > 0) {
                setActiveApp(applications[0]);
                setActiveAppId(applications[0].id);
              }
            }}
          >
            <ShieldAlert size={18} />
            Reviewer Queue
          </button>
          <button 
            className={`tab-btn ${activeTab === 'compliance' ? 'active' : ''}`}
            onClick={() => { setActiveTab('compliance'); setErrorMsg(''); setSuccessMsg(''); fetchStats(); }}
          >
            <BarChart2 size={18} />
            Compliance Dashboard
          </button>
        </nav>
      </header>

      {/* Main Portals switcher */}
      <main>
        
        {/* APPLICANT PORTAL */}
        {activeTab === 'applicant' && (
          <div className="portal-view portal-grid">
            {/* Form submission card */}
            <div className="glass-card">
              <h2 style={{ fontFamily: 'var(--font-title)', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <FileText size={22} color="var(--accent-blue)" />
                Intake Questionnaire
              </h2>
              
              <form onSubmit={handleCreateApplication}>
                <div className="form-group">
                  <label className="form-label">Full Legal Name</label>
                  <input 
                    type="text" 
                    className="glass-input"
                    placeholder="e.g. John Doe (triggers: PEP_John, Fail_KYC, Low_Credit)"
                    value={formData.applicant_name}
                    onChange={(e) => setFormData({...formData, applicant_name: e.target.value})}
                    required
                  />
                </div>
                
                <div className="form-group">
                  <label className="form-label">Email Address</label>
                  <input 
                    type="email" 
                    className="glass-input"
                    placeholder="john.doe@example.com"
                    value={formData.applicant_email}
                    onChange={(e) => setFormData({...formData, applicant_email: e.target.value})}
                    required
                  />
                </div>

                <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                  <div>
                    <label className="form-label">Stated Annual Income ($)</label>
                    <input 
                      type="number" 
                      className="glass-input"
                      placeholder="120000"
                      value={formData.annual_income}
                      onChange={(e) => setFormData({...formData, annual_income: e.target.value})}
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Requested Loan ($)</label>
                    <input 
                      type="number" 
                      className="glass-input"
                      placeholder="25000"
                      value={formData.loan_amount}
                      onChange={(e) => setFormData({...formData, loan_amount: e.target.value})}
                      required
                    />
                  </div>
                </div>

                <div className="form-group">
                  <label className="form-label">Purpose of Funding</label>
                  <select 
                    className="glass-input"
                    value={formData.loan_purpose}
                    onChange={(e) => setFormData({...formData, loan_purpose: e.target.value})}
                  >
                    <option value="Debt Consolidation">Debt Consolidation</option>
                    <option value="Home Improvement">Home Improvement</option>
                    <option value="Business Expansion">Business Expansion</option>
                    <option value="Educational Expenses">Educational Expenses</option>
                    <option value="Other">Other / Emergency Expenses</option>
                  </select>
                </div>

                {/* File Upload zone */}
                <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '0.95rem', color: 'var(--text-muted)', margin: '1.5rem 0 0.5rem' }}>Supporting Verifications</h3>
                
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                  <div>
                    <label className="form-label" style={{ fontSize: '0.8rem' }}>Government ID (PAN / Aadhaar)</label>
                    <div className="file-upload-zone" onClick={() => document.getElementById('id-upload').click()}>
                      <Upload size={18} color={idFile ? 'var(--color-success)' : 'var(--text-muted)'} />
                      <span style={{ fontSize: '0.75rem', color: idFile ? 'var(--color-success)' : 'var(--text-muted)' }}>
                        {idFile ? idFile.name : "Select ID File (pdf/jpg)"}
                      </span>
                      <input 
                        id="id-upload" 
                        type="file" 
                        style={{ display: 'none' }} 
                        onChange={(e) => setIdFile(e.target.files[0])}
                      />
                    </div>
                  </div>

                  <div>
                    <label className="form-label" style={{ fontSize: '0.8rem' }}>Income Statement (Bank slip)</label>
                    <div className="file-upload-zone" onClick={() => document.getElementById('inc-upload').click()}>
                      <Upload size={18} color={incomeFile ? 'var(--color-success)' : 'var(--text-muted)'} />
                      <span style={{ fontSize: '0.75rem', color: incomeFile ? 'var(--color-success)' : 'var(--text-muted)' }}>
                        {incomeFile ? incomeFile.name : "Select Statement (pdf/jpg)"}
                      </span>
                      <input 
                        id="inc-upload" 
                        type="file" 
                        style={{ display: 'none' }} 
                        onChange={(e) => setIncomeFile(e.target.files[0])}
                      />
                    </div>
                  </div>
                </div>

                <button type="submit" className="glass-button" style={{ width: '100%', justifyContent: 'center' }} disabled={loading}>
                  {loading ? (
                    <>
                      <div className="spinner"></div>
                      Encrypting & Saving Profile...
                    </>
                  ) : (
                    <>
                      Verify Profile & Start Agents
                      <ArrowRight size={18} />
                    </>
                  )}
                </button>
              </form>

              {successMsg && <div style={{ color: 'var(--color-success)', marginTop: '1rem', fontSize: '0.9rem' }}>{successMsg}</div>}
              {errorMsg && <div style={{ color: 'var(--color-error)', marginTop: '1rem', fontSize: '0.9rem' }}>{errorMsg}</div>}
            </div>

            {/* Live Pipeline progression tracker */}
            <div className="glass-card pipeline-status-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <h2 style={{ fontFamily: 'var(--font-title)' }}>Live Multi-Agent Pipeline</h2>
                {activeApp && (
                  <span className={`badge badge-${activeApp.status.toLowerCase()}`}>
                    {activeApp.status}
                  </span>
                )}
              </div>
              
              {activeApp ? (
                <div style={{ display: 'flex', flexDirection: 'column', flex: 1 }}>
                  <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '10px', fontSize: '0.85rem', marginBottom: '1.5rem', border: '1px solid var(--border-glass)' }}>
                    <div><strong>Applicant Reference ID:</strong> #{activeApp.id}</div>
                    <div><strong>Subject:</strong> {activeApp.applicant_name} ({activeApp.applicant_email})</div>
                    <div><strong>Funding Limit Stated:</strong> ${activeApp.loan_amount.toLocaleString()}</div>
                    {polling && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem', color: 'var(--accent-blue)' }}>
                        <div className="pulse-dot"></div>
                        <span>Simulating Agent consensus processing...</span>
                      </div>
                    )}
                  </div>

                  <div className="pipeline-nodes">
                    {/* Input Gatekeeper */}
                    <div className="node passed">
                      <div className="node-icon"><ShieldCheck size={18} /></div>
                      <div className="node-content">
                        <div className="node-title">
                          <span>Input Gatekeeper</span>
                          <span className="badge badge-approved">PASSED</span>
                        </div>
                        <div className="node-desc">Files formatted, PII checked, signed, and saved securely.</div>
                      </div>
                    </div>

                    {/* OCR Extraction */}
                    {(() => {
                      const idDoc = activeApp.documents.find(d => d.file_type === 'ID_PROOF');
                      const incomeDoc = activeApp.documents.find(d => d.file_type === 'INCOME_STATEMENT');
                      const hasDoc = idDoc || incomeDoc;
                      const status = hasDoc ? 'passed' : (activeApp.status === 'RECEIVED' ? 'active' : 'passed');
                      
                      return (
                        <div className={`node ${status}`}>
                          <div className="node-icon"><FileText size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>OCR Data Extraction Agent</span>
                              <span className={`badge badge-${status === 'passed' ? 'approved' : 'processing'}`}>
                                {status === 'passed' ? 'PASSED' : 'PROCESSING'}
                              </span>
                            </div>
                            <div className="node-desc">
                              {status === 'passed' ? (
                                <div>
                                  Document OCR successfully completed.
                                  {idDoc?.extracted_data && (
                                    <div style={{ fontSize: '0.75rem', background: 'rgba(255,255,255,0.03)', padding: '0.4rem', borderRadius: '6px', marginTop: '0.4rem' }}>
                                      Extracted Name: <strong>{idDoc.extracted_data.extracted_name}</strong> | ID: <strong>{idDoc.extracted_data.extracted_id}</strong>
                                    </div>
                                  )}
                                </div>
                              ) : "Reading documents and converting pixels to text..."}
                            </div>
                          </div>
                        </div>
                      );
                    })()}

                    {/* KYC Agent */}
                    {(() => {
                      const state = getAgentNodeStatus('KYC');
                      return (
                        <div className={`node ${state.status.toLowerCase()}`}>
                          <div className="node-icon"><UserCheck size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>KYC Verification Agent</span>
                              <span className={`badge badge-${state.status === 'PASSED' ? 'approved' : (state.status === 'FAILED' ? 'rejected' : (state.status === 'WARNING' ? 'pending' : 'received'))}`}>
                                {state.status}
                              </span>
                            </div>
                            <div className="node-desc">{state.desc} (Confidence: {Math.round(state.confidence * 100)}%)</div>
                          </div>
                        </div>
                      );
                    })()}

                    {/* AML Screening */}
                    {(() => {
                      const state = getAgentNodeStatus('AML');
                      return (
                        <div className={`node ${state.status.toLowerCase()}`}>
                          <div className="node-icon"><ShieldCheck size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>AML & PEP Compliance Agent</span>
                              <span className={`badge badge-${state.status === 'PASSED' ? 'approved' : (state.status === 'FAILED' ? 'rejected' : (state.status === 'WARNING' ? 'pending' : 'received'))}`}>
                                {state.status}
                              </span>
                            </div>
                            <div className="node-desc">{state.desc} (Confidence: {Math.round(state.confidence * 100)}%)</div>
                          </div>
                        </div>
                      );
                    })()}

                    {/* Risk Scoring */}
                    {(() => {
                      const state = getAgentNodeStatus('RISK');
                      return (
                        <div className={`node ${state.status.toLowerCase()}`}>
                          <div className="node-icon"><Landmark size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>Risk Assessment Agent</span>
                              <span className={`badge badge-${state.status === 'PASSED' ? 'approved' : (state.status === 'FAILED' ? 'rejected' : (state.status === 'WARNING' ? 'pending' : 'received'))}`}>
                                {state.status}
                              </span>
                            </div>
                            <div className="node-desc">{state.desc} (Confidence: {Math.round(state.confidence * 100)}%)</div>
                          </div>
                        </div>
                      );
                    })()}

                    {/* Fraud Detection */}
                    {(() => {
                      const state = getAgentNodeStatus('FRAUD');
                      return (
                        <div className={`node ${state.status.toLowerCase()}`}>
                          <div className="node-icon"><ShieldAlert size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>Fraud Detection Agent</span>
                              <span className={`badge badge-${state.status === 'PASSED' ? 'approved' : (state.status === 'FAILED' ? 'rejected' : (state.status === 'WARNING' ? 'pending' : 'received'))}`}>
                                {state.status}
                              </span>
                            </div>
                            <div className="node-desc">{state.desc} (Confidence: {Math.round(state.confidence * 100)}%)</div>
                          </div>
                        </div>
                      );
                    })()}

                    {/* Decision Agent & Output Gatekeeper */}
                    {(() => {
                      const state = getAgentNodeStatus('DECISION');
                      const finalStatus = activeApp.status;
                      const badgeClass = finalStatus === 'APPROVED' ? 'approved' : (finalStatus === 'REJECTED' ? 'rejected' : (finalStatus === 'HITL_REVIEW' ? 'pending' : 'processing'));
                      return (
                        <div className={`node ${badgeClass === 'processing' ? 'received' : 'passed'}`}>
                          <div className="node-icon"><CheckCircle size={18} /></div>
                          <div className="node-content">
                            <div className="node-title">
                              <span>Decision Agent Recommendation</span>
                              <span className={`badge badge-${badgeClass}`}>
                                {finalStatus}
                              </span>
                            </div>
                            <div className="node-desc" style={{ marginTop: '0.4rem', fontWeight: '500', color: 'var(--text-main)' }}>
                              {activeApp.decision_reasoning || "Awaiting consensus from agent subcomponents..."}
                            </div>
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', flex: 1, padding: '3rem', color: 'var(--text-muted)', textAlign: 'center' }}>
                  <Activity size={48} style={{ color: 'var(--text-dark)', marginBottom: '1rem' }} />
                  <p>Submit the Intake form to view multi-agent assessments in real-time.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* REVIEWER QUEUE PORTAL */}
        {activeTab === 'reviewer' && (
          <div className="portal-view review-panel">
            {/* Left side list */}
            <div className="glass-card" style={{ padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '750px', overflowY: 'auto' }}>
              <h3 style={{ fontFamily: 'var(--font-title)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Clock size={18} color="var(--accent-blue)" />
                Referrals & Tasks
              </h3>
              
              <div className="queue-list">
                {applications.length > 0 ? (
                  applications.map(app => (
                    <div 
                      key={app.id} 
                      className={`queue-item ${activeAppId === app.id ? 'active' : ''}`}
                      onClick={() => {
                        setActiveApp(app);
                        setActiveAppId(app.id);
                        setErrorMsg('');
                        setSuccessMsg('');
                      }}
                    >
                      <div className="queue-item-header">
                        <span style={{ fontWeight: '600', fontSize: '0.95rem' }}>{app.applicant_name}</span>
                        <span className={`badge badge-${app.status.toLowerCase()}`} style={{ fontSize: '0.65rem' }}>
                          {app.status}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Stated Income: ${app.annual_income.toLocaleString()}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Loan Amount: ${app.loan_amount.toLocaleString()}</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--text-dark)', marginTop: '0.4rem' }}>ID Reference: #{app.id}</div>
                    </div>
                  ))
                ) : (
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-dark)', textAlign: 'center', padding: '2rem' }}>No applications registered yet.</p>
                )}
              </div>
            </div>

            {/* Right side details card */}
            <div className="glass-card">
              {activeApp ? (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem', marginBottom: '1.5rem' }}>
                    <div>
                      <h2 style={{ fontFamily: 'var(--font-title)' }}>Application Audit ID: #{activeApp.id}</h2>
                      <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Applicant Name: {activeApp.applicant_name} | Email: {activeApp.applicant_email}</p>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span className={`badge badge-${activeApp.status.toLowerCase()}`} style={{ fontSize: '0.9rem' }}>
                        {activeApp.status}
                      </span>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.3rem' }}>
                        Agent Confidence: {Math.round(activeApp.confidence_score * 100)}%
                      </div>
                    </div>
                  </div>

                  {/* Comparative Cards / Highlights */}
                  <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.1rem', marginBottom: '1rem' }}>Validation Differences</h3>
                  
                  {activeApp.documents.length > 0 ? (
                    <div className="comparison-grid">
                      {/* Intake Parameters */}
                      <div className="comparison-card">
                        <div className="comparison-title">
                          <UserCheck size={16} />
                          Intake Profile Parameters
                        </div>
                        <div className="field-diff-row">
                          <span>Applicant Name</span>
                          <strong>{activeApp.applicant_name}</strong>
                        </div>
                        <div className="field-diff-row">
                          <span>Stated Income</span>
                          <strong>${activeApp.annual_income.toLocaleString()}/yr</strong>
                        </div>
                        <div className="field-diff-row">
                          <span>Requested Loan</span>
                          <strong>${activeApp.loan_amount.toLocaleString()}</strong>
                        </div>
                      </div>

                      {/* OCR Extracted parameters */}
                      {(() => {
                        const idDoc = activeApp.documents.find(d => d.file_type === 'ID_PROOF');
                        const incDoc = activeApp.documents.find(d => d.file_type === 'INCOME_STATEMENT');
                        
                        const extractedName = idDoc?.extracted_data?.extracted_name || 'N/A';
                        const extractedId = idDoc?.extracted_data?.extracted_id || 'N/A';
                        const monthlyIncome = incDoc?.extracted_data?.extracted_monthly_income;
                        const annualEst = monthlyIncome ? (monthlyIncome * 12) : null;
                        
                        // Detect mismatch
                        const cleanApp = "".join(activeApp.applicant_name.split()).lower();
                        const cleanExt = "".join(extractedName.split()).lower();
                        const nameMismatch = cleanExt !== 'n/a' && !(cleanApp.includes(cleanExt) || cleanExt.includes(cleanApp));

                        return (
                          <div className="comparison-card">
                            <div className="comparison-title">
                              <FileText size={16} />
                              OCR Extracted Details
                            </div>
                            <div className={`field-diff-row ${nameMismatch ? 'alert' : ''}`}>
                              <span>Extracted ID Name</span>
                              <strong>{extractedName} {nameMismatch && "(MISMATCH)"}</strong>
                            </div>
                            <div className="field-diff-row">
                              <span>Government ID</span>
                              <strong>{extractedId}</strong>
                            </div>
                            <div className="field-diff-row">
                              <span>Statement Monthly Income</span>
                              <strong>{monthlyIncome ? `$${monthlyIncome.toLocaleString()}` : 'N/A'}</strong>
                            </div>
                            {annualEst && (
                              <div className="field-diff-row">
                                <span>Projected Income (x12)</span>
                                <strong>${annualEst.toLocaleString()}/yr</strong>
                              </div>
                            )}
                          </div>
                        );
                      })()}
                    </div>
                  ) : (
                    <div style={{ background: 'rgba(255,255,255,0.02)', padding: '1.25rem', borderRadius: '10px', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
                      No verification documents uploaded for this application. (Consensus calculations based on default system assumptions).
                    </div>
                  )}

                  {/* Agent Assessments details */}
                  <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.1rem', marginBottom: '1rem' }}>Granular Agent Findings</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginBottom: '2rem' }}>
                    {activeApp.assessments.map(assess => {
                      if (['DECISION', 'GATEKEEPER_OUT'].includes(assess.agent_type)) return null;
                      return (
                        <div key={assess.id} style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--border-glass)', padding: '0.8rem 1rem', borderRadius: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div>
                            <strong>{assess.agent_type} Agent Check:</strong>{' '}
                            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                              {assess.findings?.reason || "Check complete."}
                            </span>
                          </div>
                          <span className={`badge badge-${assess.status === 'PASSED' ? 'approved' : (assess.status === 'FAILED' ? 'rejected' : 'pending')}`} style={{ fontSize: '0.7rem' }}>
                            {assess.status}
                          </span>
                        </div>
                      );
                    })}
                  </div>

                  {/* Manual Reviewer Override form */}
                  {activeApp.status === 'HITL_REVIEW' ? (
                    <div style={{ background: 'rgba(59, 130, 246, 0.04)', border: '1px solid rgba(59, 130, 246, 0.15)', padding: '1.5rem', borderRadius: '14px' }}>
                      <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.4rem', marginBottom: '1rem' }}>
                        <ShieldCheck size={20} color="var(--accent-blue)" />
                        Reviewer Action Form
                      </h3>
                      
                      <form onSubmit={handleReviewOverride}>
                        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                          <div>
                            <label className="form-label">Reviewer Legal Name / Signature</label>
                            <input 
                              type="text" 
                              className="glass-input" 
                              placeholder="e.g. Compliance Officer Sarah" 
                              value={reviewForm.reviewer_name}
                              onChange={(e) => setReviewForm({...reviewForm, reviewer_name: e.target.value})}
                              required 
                            />
                          </div>
                          <div>
                            <label className="form-label">Override Override Decision</label>
                            <select 
                              className="glass-input"
                              value={reviewForm.action}
                              onChange={(e) => setReviewForm({...reviewForm, action: e.target.value})}
                            >
                              <option value="APPROVE">APPROVE (Override & Auto-Fund)</option>
                              <option value="REJECT">REJECT (Override & Auto-Cancel)</option>
                            </select>
                          </div>
                        </div>

                        <div className="form-group">
                          <label className="form-label">Review Comments & Override Rationale</label>
                          <textarea 
                            rows="3" 
                            className="glass-input" 
                            placeholder="Detail your audit findings and justification for manual override..."
                            value={reviewForm.reasoning}
                            onChange={(e) => setReviewForm({...reviewForm, reasoning: e.target.value})}
                            required
                          ></textarea>
                        </div>

                        <button type="submit" className="glass-button" disabled={loading}>
                          {loading ? <div className="spinner"></div> : "Submit Audit Decision"}
                        </button>
                      </form>

                      {successMsg && <div style={{ color: 'var(--color-success)', marginTop: '1rem', fontSize: '0.9rem' }}>{successMsg}</div>}
                      {errorMsg && <div style={{ color: 'var(--color-error)', marginTop: '1rem', fontSize: '0.9rem' }}>{errorMsg}</div>}
                    </div>
                  ) : (
                    <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border-glass)', padding: '1.25rem', borderRadius: '12px', fontSize: '0.85rem' }}>
                      <strong>Audit Log Rationale:</strong>{' '}
                      <span style={{ color: 'var(--text-muted)' }}>
                        {activeApp.decision_reasoning || "Consensus approved."}
                      </span>
                    </div>
                  )}

                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '5rem', color: 'var(--text-muted)' }}>
                  <Eye size={48} style={{ color: 'var(--text-dark)', marginBottom: '1.25rem' }} />
                  <p>Select an application from the referrals queue to begin review.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* COMPLIANCE DASHBOARD */}
        {activeTab === 'compliance' && stats && (
          <div className="portal-view">
            {/* Metric counters */}
            <div className="metrics-row">
              <div className="glass-card metric-card">
                <div className="metric-label">Total Applications Ingested</div>
                <div className="metric-value" style={{ color: 'var(--accent-blue)' }}>{stats.total_applications}</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dark)' }}>Audited since startup</div>
              </div>

              <div className="glass-card metric-card">
                <div className="metric-label">Approval Rate</div>
                <div className="metric-value" style={{ color: 'var(--color-success)' }}>{stats.approval_rate}%</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dark)' }}>Approved applications</div>
              </div>

              <div className="glass-card metric-card">
                <div className="metric-label">Review Queue Referrals</div>
                <div className="metric-value" style={{ color: 'var(--color-warning)' }}>{stats.pending_review_count}</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dark)' }}>Awaiting human intervention</div>
              </div>

              <div className="glass-card metric-card">
                <div className="metric-label">Human Override Rate</div>
                <div className="metric-value" style={{ color: 'var(--accent-purple)' }}>{stats.override_rate}%</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dark)' }}>Of completed applications</div>
              </div>
            </div>

            {/* Graphs / Analytics */}
            <div className="chart-section">
              {/* Agent metrics chart */}
              <div className="glass-card" style={{ height: '350px' }}>
                <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.1rem', marginBottom: '1rem' }}>Multi-Agent Performance Counters</h3>
                <ResponsiveContainer width="100%" height="85%">
                  <BarChart data={stats.agent_performance}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                    <XAxis dataKey="agent_type" stroke="var(--text-muted)" fontSize={12} />
                    <YAxis stroke="var(--text-muted)" fontSize={12} />
                    <Tooltip contentStyle={{ background: '#0e122b', border: '1px solid var(--border-glass)', borderRadius: '8px' }} />
                    <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                    <Bar dataKey="passed_count" name="Passed Checks" fill="var(--color-success)" opacity={0.8} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="warning_count" name="Warnings" fill="var(--color-warning)" opacity={0.8} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="failed_count" name="Failed Checks" fill="var(--color-error)" opacity={0.8} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Status breakdown Pie Chart */}
              <div className="glass-card" style={{ height: '350px', display: 'flex', flexDirection: 'column' }}>
                <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.1rem', marginBottom: '0.5rem' }}>Application Status Balance</h3>
                
                {stats.total_applications > 0 ? (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 1 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={[
                            { name: 'Approved', value: stats.approved_count },
                            { name: 'Rejected', value: stats.rejected_count },
                            { name: 'Pending Review', value: stats.pending_review_count }
                          ].filter(d => d.value > 0)}
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={80}
                          paddingAngle={5}
                          dataKey="value"
                        >
                          <Cell fill="var(--color-success)" />
                          <Cell fill="var(--color-error)" />
                          <Cell fill="var(--color-warning)" />
                        </Pie>
                        <Tooltip contentStyle={{ background: '#0e122b', border: '1px solid var(--border-glass)' }} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', fontSize: '0.8rem', paddingRight: '1rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                        <div style={{ width: '10px', height: '10px', background: 'var(--color-success)', borderRadius: '2px' }}></div>
                        Approved: <strong>{stats.approved_count}</strong>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                        <div style={{ width: '10px', height: '10px', background: 'var(--color-error)', borderRadius: '2px' }}></div>
                        Rejected: <strong>{stats.rejected_count}</strong>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                        <div style={{ width: '10px', height: '10px', background: 'var(--color-warning)', borderRadius: '2px' }}></div>
                        Pending: <strong>{stats.pending_review_count}</strong>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flex: 1, alignItems: 'center', justifyContent: 'center', color: 'var(--text-dark)', fontSize: '0.85rem' }}>
                    No audit records logged yet.
                  </div>
                )}
              </div>
            </div>

            {/* Structured Audit Logs search and table */}
            <div className="glass-card audit-logs-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '1rem' }}>
                <h3 style={{ fontFamily: 'var(--font-title)', fontSize: '1.2rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <Activity size={20} color="var(--accent-cyan)" />
                  Immutable System Audit Logs
                </h3>
                
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(0,0,0,0.2)', padding: '0.4rem 0.8rem', borderRadius: '10px', border: '1px solid var(--border-glass)' }}>
                  <Search size={16} color="var(--text-muted)" />
                  <input 
                    type="text" 
                    placeholder="Search logs..." 
                    style={{ background: 'transparent', border: 'none', outline: 'none', color: '#fff', fontSize: '0.85rem', width: '200px' }}
                    value={logFilter}
                    onChange={(e) => setLogFilter(e.target.value)}
                  />
                </div>
              </div>

              <div className="log-table-container">
                <table className="log-table">
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>Application</th>
                      <th>Action type</th>
                      <th>Details & Findings</th>
                      <th>Actor</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.recent_logs && stats.recent_logs.length > 0 ? (
                      stats.recent_logs
                        .filter(log => {
                          const query = logFilter.toLowerCase();
                          return (
                            log.action.toLowerCase().includes(query) ||
                            log.details.toLowerCase().includes(query) ||
                            log.actor.toLowerCase().includes(query) ||
                            (log.application_id && log.application_id.toString().includes(query))
                          );
                        })
                        .map(log => (
                          <tr key={log.id}>
                            <td style={{ color: 'var(--text-dark)', fontSize: '0.8rem' }}>
                              {new Date(log.timestamp).toLocaleString()}
                            </td>
                            <td>{log.application_id ? `#${log.application_id}` : 'GLOBAL'}</td>
                            <td>
                              <span style={{ 
                                fontSize: '0.7rem', 
                                fontWeight: '700', 
                                background: log.action === 'HITL_DECISION' ? 'rgba(139, 92, 246, 0.15)' : (log.action === 'AGENT_RUN' ? 'rgba(6, 182, 212, 0.15)' : 'rgba(255,255,255,0.05)'),
                                color: log.action === 'HITL_DECISION' ? 'var(--accent-purple)' : (log.action === 'AGENT_RUN' ? 'var(--accent-cyan)' : 'var(--text-main)'),
                                padding: '0.15rem 0.5rem', 
                                borderRadius: '4px',
                                border: '1px solid rgba(255,255,255,0.05)'
                              }}>
                                {log.action}
                              </span>
                            </td>
                            <td>{log.details}</td>
                            <td style={{ fontWeight: '600', color: 'var(--accent-cyan)' }}>{log.actor}</td>
                          </tr>
                        ))
                    ) : (
                      <tr>
                        <td colSpan="5" style={{ textAlign: 'center', color: 'var(--text-dark)', padding: '2rem' }}>No audit logs available.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
