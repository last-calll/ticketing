import { useEffect, useState } from 'react';
import api from './api';
import './App.css';
import { Pie, Bar } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement } from 'chart.js';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement);

function App() {
  const statusFlow = {
    'OPEN': ['IN_PROGRESS', 'RESOLVED', 'CLOSED'],
    'IN_PROGRESS': ['RESOLVED', 'OPEN'],
    'RESOLVED': ['CLOSED', 'IN_PROGRESS'],
    'CLOSED': ['OPEN']
  };

  // Roles are now just OPERATOR and MANAGER
  const [role, setRole] = useState('OPERATOR');
  const [tickets, setTickets] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [statusDrafts, setStatusDrafts] = useState({});
  const [updatingTicketId, setUpdatingTicketId] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [history, setHistory] = useState([]);
  const [priorityFilter, setPriorityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [categoryView, setCategoryView] = useState('overall');
  const [expandedTicketId, setExpandedTicketId] = useState(null);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [editingCommentId, setEditingCommentId] = useState(null);
  const [editingCommentBody, setEditingCommentBody] = useState('');

  const refreshTickets = async () => {
    try {
      const res = await api.get('/tickets');
      setTickets(res.data);

      // Initialize status drafts
      const drafts = {};
      res.data.forEach((ticket) => {
        drafts[ticket.id] = ticket.status?.name;
      });
      setStatusDrafts(drafts);
    } catch (err) {
      console.error('Error fetching tickets:', err);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const res = await api.get('/analytics/summary');
      setAnalytics(res.data);
    } catch (err) {
      console.error('Error fetching analytics:', err);
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await api.get('/ticket-history');
      setHistory(res.data);
    } catch (err) {
      console.error('Error fetching history:', err);
    }
  };

  useEffect(() => {
    refreshTickets();
  }, []);

  // Refresh analytics whenever the user switches to Manager mode
  useEffect(() => {
    if (role === 'MANAGER') {
      fetchAnalytics();
      fetchHistory();
    }
  }, [role]);

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this ticket?')) return;
    try {
      await api.delete(`/tickets/${id}`);
      setTickets((prev) => prev.filter((t) => t.id !== id));
    } catch (err) {
      alert('Failed to delete.');
    }
  };

  const handleStatusUpdate = async (ticket) => {
    const newStatus = statusDrafts[ticket.id];
    if (newStatus === ticket.status?.name) return;

    try {
      setUpdatingTicketId(ticket.id);
      await api.patch(`/tickets/${ticket.id}/status`, {
        status: newStatus,
        staff_id: 1, // Placeholder for Manager/Operator ID
      });
      await refreshTickets();
      if (role === 'MANAGER') {
        await fetchAnalytics();
      }
    } catch (err) {
      const message = err?.response?.data?.detail || err?.message || 'Unknown error';
      alert(`Status update failed: ${message}`);
    } finally {
      setUpdatingTicketId(null);
    }
  };

  const toggleComments = async (ticketId) => {
    if (expandedTicketId === ticketId) {
      setExpandedTicketId(null);
      setComments([]);
    } else {
      setExpandedTicketId(ticketId);
      try {
        setEditingCommentId(null);
        setEditingCommentBody('');
        const res = await api.get(`/tickets/${ticketId}/comments`);
        setComments(res.data);
      } catch (err) {
        console.error("Error fetching comments:", err);
      }
    }
  };

  const handleAddComment = async (ticketId) => {
    if (!newComment.trim()) return;
    try {
      const res = await api.post(`/tickets/${ticketId}/comments`, {
        body: newComment,
        staff_id: 1, // Placeholder for manager/operator
      });
      setComments([...comments, res.data]);
      setNewComment('');
    } catch (err) {
      alert('Failed to add comment.');
    }
  };

  const handleEditComment = async (ticketId, commentId) => {
    try {
      const res = await api.patch(`/tickets/${ticketId}/comments/${commentId}`, { body: editingCommentBody });
      setComments(comments.map(c => c.id === commentId ? res.data : c));
      setEditingCommentId(null);
      setEditingCommentBody('');
    } catch (err) {
      alert('Failed to edit comment.');
    }
  };

  const handleDeleteComment = async (ticketId, commentId) => {
    if (!window.confirm('Delete this comment?')) return;
    try {
      await api.delete(`/tickets/${ticketId}/comments/${commentId}`);
      setComments(comments.filter(c => c.id !== commentId));
      // Also clean up local ticket cache manually so it reflects right away without refresh
      setTickets(tickets.map(t => t.id === ticketId ? { ...t, comments: (t.comments || []).filter(c => c.id !== commentId) } : t));
    } catch (err) {
      alert('Failed to delete comment.');
    }
  };

  const displayedTickets = tickets.filter((t) => {
    if (searchTerm && !t.vehicle_id.toLowerCase().includes(searchTerm.toLowerCase())) return false;
    if (priorityFilter && t.priority?.code !== priorityFilter) return false;
    if (statusFilter && t.status?.name !== statusFilter) return false;
    if (dateFrom && new Date(t.created_at) < new Date(dateFrom)) return false;
    if (dateTo && new Date(t.created_at) > new Date(dateTo)) return false;
    return true;
  });

  const urgentTickets = displayedTickets.filter(t => t.priority?.code === 'URGENT' || t.priority?.code === 'HIGH');
  const regularTickets = displayedTickets.filter(t => t.priority?.code !== 'URGENT' && t.priority?.code !== 'HIGH');

  const renderTicketCard = (t) => {
    const priorityClass = (t.priority?.code === 'HIGH' || t.priority?.code === 'URGENT') ? 'high-priority' : 'low-priority';
    const currentStatus = t.status?.name;
    const availableOptions = statusFlow[currentStatus] || [];

    return (
      <div key={t.id} className={`ticket-item ${priorityClass}`}>
        <div className="ticket-header">
          <span className="ticket-title">{t.title}</span>
          <div className="header-actions">
            <span className="badge">{currentStatus}</span>
            <button onClick={() => handleDelete(t.id)} className="btn-delete">Delete</button>
          </div>
        </div>
        <p className="ticket-meta"><strong>Vehicle:</strong> {t.vehicle_id} | <strong>Priority:</strong> {t.priority?.label}</p>

        <div className="status-row">
          <select
            value={statusDrafts[t.id] || currentStatus}
            onChange={(e) => setStatusDrafts({ ...statusDrafts, [t.id]: e.target.value })}
          >
            <option value={currentStatus}>{currentStatus} (Current)</option>
            {availableOptions.map(opt => <option key={opt} value={opt}>{opt}</option>)}
          </select>
          <button
            className="btn-status"
            onClick={() => handleStatusUpdate(t)}
            disabled={updatingTicketId === t.id}
          >
            {updatingTicketId === t.id ? '...' : 'Update'}
          </button>
        </div>
        <p className="ticket-desc">{t.description}</p>

        <div className="ticket-actions" style={{ marginTop: '10px', paddingTop: '10px', borderTop: '1px solid #eee' }}>
          <button onClick={() => toggleComments(t.id)} className="btn-status">
            {expandedTicketId === t.id ? 'Hide Comments' : 'View Comments'}
          </button>
        </div>

        {expandedTicketId === t.id && (
          <div className="comments-section" style={{ marginTop: '15px', padding: '10px', backgroundColor: '#f9fafb', borderRadius: '6px' }}>
            <h4 style={{ margin: '0 0 10px 0' }}>Comments</h4>
            <div className="comments-list" style={{ marginBottom: '10px', maxHeight: '150px', overflowY: 'auto' }}>
              {comments.length === 0 ? <p style={{ fontSize: '0.9em', color: '#666' }}>No comments yet.</p> : comments.map(c => (
                <div key={c.id} className="comment-item" style={{ marginBottom: '8px', paddingBottom: '8px', borderBottom: '1px solid #ddd' }}>

                  {editingCommentId === c.id ? (
                    <div style={{ display: 'flex', gap: '5px', marginTop: '5px' }}>
                      <input
                        type="text"
                        value={editingCommentBody}
                        onChange={(e) => setEditingCommentBody(e.target.value)}
                        style={{ flex: 1, padding: '4px', borderRadius: '4px', border: '1px solid #ccc' }}
                      />
                      <button onClick={() => handleEditComment(t.id, c.id)} className="btn-mini">Save</button>
                      <button onClick={() => setEditingCommentId(null)} className="btn-mini" style={{ background: '#999' }}>Cancel</button>
                    </div>
                  ) : (
                    <>
                      <strong style={{ fontSize: '0.85em', color: '#4a90e2' }}>Staff {c.staff_id}:</strong>
                      <span style={{ fontSize: '0.9em', marginLeft: '5px' }}>{c.body}</span>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2px' }}>
                        <div style={{ fontSize: '0.75em', color: '#999' }}>{new Date(c.created_at).toLocaleString()}</div>
                        <div style={{ display: 'flex', gap: '5px' }}>
                          <button onClick={() => { setEditingCommentId(c.id); setEditingCommentBody(c.body); }} className="btn-mini" style={{ padding: '2px 5px', fontSize: '0.75rem', background: 'transparent', color: '#4a90e2', border: '1px solid #4a90e2' }}>Edit</button>
                          <button onClick={() => handleDeleteComment(t.id, c.id)} className="btn-mini" style={{ padding: '2px 5px', fontSize: '0.75rem', background: 'transparent', color: '#d9534f', border: '1px solid #d9534f' }}>Delete</button>
                        </div>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>
            <div className="add-comment" style={{ display: 'flex', gap: '10px' }}>
              <input type="text" value={newComment} onChange={(e) => setNewComment(e.target.value)} placeholder="Add a note..." style={{ flex: 1, padding: '6px', borderRadius: '4px', border: '1px solid #ccc' }} />
              <button onClick={() => handleAddComment(t.id)} className="btn-status">Submit</button>
            </div>
          </div>
        )}

      </div>
    );
  };

  return (
    <div className="container">
      <header className="app-header">
        <div>
          <h1>Logistics Admin</h1>
          <p className="subtitle">Role: <strong>{role}</strong></p>
        </div>
        <div className="role-switcher">
          <button className={role === 'OPERATOR' ? 'active' : ''} onClick={() => setRole('OPERATOR')}>Operator</button>
          <button className={role === 'MANAGER' ? 'active' : ''} onClick={() => setRole('MANAGER')}>Manager</button>
        </div>
      </header>

      {role === 'MANAGER' && analytics && (
        <section className="manager-dashboard-v2">
          <div className="analytics-grid">

            {/* CARD 1: Quick Stats */}
            <div className="stat-card highlights">
              <div className="mini-stat">
                <label>Total Active</label>
                <p>{tickets.length}</p>
              </div>
              <div className="mini-stat">
                <label>Urgent</label>
                <p className="text-red">{tickets.filter(t => t.priority === 'URGENT').length}</p>
              </div>
            </div>

            {/* CARD 2: Problem Categories Bar Chart with Toggle */}
            <div className="stat-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
                <h3 style={{ margin: 0 }}>Problem Categories</h3>
                <div className="chart-toggle">
                  <button
                    className={categoryView === 'overall' ? 'active-mini' : 'btn-mini'}
                    onClick={() => setCategoryView('overall')}
                  >Overall</button>
                  <button
                    className={categoryView === 'monthly' ? 'active-mini' : 'btn-mini'}
                    onClick={() => setCategoryView('monthly')}
                  >This Month</button>
                </div>
              </div>

              {analytics && (
                <Bar
                  data={{
                    labels: categoryView === 'overall'
                      ? Object.keys(analytics.categories || {})
                      : Object.keys(analytics.categories_monthly || {}),
                    datasets: [{
                      label: categoryView === 'overall' ? 'Total Tickets' : 'Tickets (Current Month)',
                      data: categoryView === 'overall'
                        ? Object.values(analytics.categories || {})
                        : Object.values(analytics.categories_monthly || {}),
                      backgroundColor: categoryView === 'overall' ? '#4a90e2' : '#f5a623', // Blue for overall, Orange for monthly
                    }]
                  }}
                  options={{ responsive: true, scales: { y: { beginAtZero: true } } }}
                />
              )}
            </div>

            {/* CARD 3: Monthly Solved Histogram */}
            <div className="stat-card">
              <h3>Problems Solved Each Month</h3>
              {analytics.monthly_solved && (
                <Bar
                  data={{
                    labels: Object.keys(analytics.monthly_solved).sort(),
                    datasets: [{
                      label: 'Solved',
                      data: Object.values(analytics.monthly_solved),
                      backgroundColor: '#10b981',
                    }]
                  }}
                  options={{ responsive: true, scales: { y: { beginAtZero: true } } }}
                />
              )}
            </div>

          </div>

          <div className="card">
            <h2>Ticket History</h2>
            <div className="ticket-list">
              {history.map(h => (
                <div key={h.id} className="ticket-item">
                  <div className="ticket-header">
                    <span className="ticket-title">Ticket #{h.ticket_id} - {h.event_type?.name || 'EVENT'}</span>
                  </div>
                  <p className="ticket-meta"><strong>Staff ID:</strong> {h.staff_id || 'System'}</p>
                  <div className="ticket-desc">
                    <pre style={{ margin: '5px 0', fontSize: '0.85em', background: '#f5f5f5', padding: '5px', overflowX: 'auto' }}>
                      {JSON.stringify(h.event_payload, null, 2)}
                    </pre>
                    <small>{new Date(h.created_at).toLocaleString()}</small>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      <section className="list-section">
        <div className="list-header-row">
          <h2>Ticket Queue</h2>
          <input
            type="text"
            placeholder="Search Vehicle ID..."
            className="search-input"
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div className="filters-row">
          <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
            <option value="">All Priorities</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="URGENT">Urgent</option>
          </select>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="OPEN">Open</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          <div>
            <label>From Date:</label>
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          </div>
          <div>
            <label>To Date:</label>
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </div>
          <button onClick={() => { setPriorityFilter(''); setStatusFilter(''); setDateFrom(''); setDateTo(''); setSearchTerm(''); }}>Clear Filters</button>
        </div>

        {urgentTickets.length > 0 && (
          <div className="urgent-zone">
            <h3 className="zone-label">⚠️ Priority</h3>
            <div className="ticket-list">{urgentTickets.map(renderTicketCard)}</div>
          </div>
        )}

        <div className="standard-zone">
          <h3 className="zone-label">General</h3>
          <div className="ticket-list">{regularTickets.map(renderTicketCard)}</div>
        </div>
      </section>
    </div>
  );
}

export default App;