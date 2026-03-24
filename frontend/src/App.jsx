import { useEffect, useState } from 'react';
import api from './api';
import './App.css';

function App() {
  // --- 2. WORKFLOW TRANSITION LOGIC ---
  const statusFlow = {
    'OPEN': ['IN_PROGRESS', 'CLOSED'],
    'IN_PROGRESS': ['RESOLVED', 'OPEN'],
    'RESOLVED': ['CLOSED', 'IN_PROGRESS'],
    'CLOSED': ['OPEN'] // Allow reopening if needed
  };

  const [role, setRole] = useState('DRIVER');
  const [categories, setCategories] = useState([]);
  const [priorities, setPriorities] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [statusDrafts, setStatusDrafts] = useState({});
  const [updatingTicketId, setUpdatingTicketId] = useState(null);
  const [searchTerm, setSearchTerm] = useState(''); 
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    vehicle_id: '',
    category_id: 1,
    priority: 'MEDIUM',
    creator_id: 1,
  });

  const refreshTickets = async () => {
    const res = await api.get('/tickets');
    setTickets(res.data);
    setStatusDrafts((prev) => {
      const next = { ...prev };
      res.data.forEach((ticket) => {
        if (!next[ticket.id]) {
          next[ticket.id] = ticket.status;
        }
      });
      return next;
    });
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [catRes, prioRes] = await Promise.all([
          api.get('/categories'),
          api.get('/priorities')
        ]);
        setCategories(catRes.data);
        setPriorities(prioRes.data);
        await refreshTickets();

        if (catRes.data.length > 0) {
          setFormData((prev) => ({ ...prev, category_id: catRes.data[0].id }));
        }
        if (prioRes.data.length > 0) {
          const preferred = prioRes.data.find((p) => p.code === 'MEDIUM')?.code || prioRes.data[0].code;
          setFormData((prev) => ({ ...prev, priority: preferred }));
        }
      } catch (err) {
        console.error('Initialization error:', err);
      }
    };

    fetchData();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    const finalValue = (name === 'category_id' || name === 'creator_id')
      ? parseInt(value, 10)
      : value;

    setFormData((prev) => ({ ...prev, [name]: finalValue }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.post('/create-ticket', formData);
      alert('Ticket sent successfully.');
      setFormData((prev) => ({ ...prev, title: '', description: '', vehicle_id: '' }));
      await refreshTickets();
    } catch (err) {
      alert('Error submitting ticket.');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this ticket?')) {
      return;
    }

    try {
      await api.delete(`/tickets/${id}`);
      setTickets((prev) => prev.filter((t) => t.id !== id));
    } catch (err) {
      alert('Failed to delete.');
    }
  };

  const handleStatusDraftChange = (ticketId, value) => {
    setStatusDrafts((prev) => ({ ...prev, [ticketId]: value }));
  };

  const handleStatusUpdate = async (ticket) => {
    const newStatus = statusDrafts[ticket.id] || ticket.status;
    if (newStatus === ticket.status) {
      alert('Please choose a different status first.');
      return;
    }

    try {
      setUpdatingTicketId(ticket.id);
      await api.patch(`/tickets/${ticket.id}/status`, {
        new_status: newStatus,
        changed_by_id: 1,
      });
      await refreshTickets();
      alert(`Status updated: ${ticket.status} -> ${newStatus}`);
    } catch (err) {
      alert('Failed to update ticket status.');
    } finally {
      setUpdatingTicketId(null);
    }
  };

  // --- FILTER LOGIC ---
  const driverTickets = tickets.filter((t) => t.creator_id === formData.creator_id);
  const baseTickets = role === 'OPERATOR' ? tickets : driverTickets;
  
  const displayedTickets = baseTickets.filter((t) => 
    t.vehicle_id.toLowerCase().includes(searchTerm.toLowerCase())
  );

  // --- DASHBOARD SPLIT LOGIC ---
  const urgentTickets = displayedTickets.filter(t => t.priority === 'URGENT' || t.priority === 'HIGH');
  const regularTickets = displayedTickets.filter(t => t.priority !== 'URGENT' && t.priority !== 'HIGH');

  const urgentCount = tickets.filter((t) => t.priority === 'URGENT').length;
  const openCount = tickets.filter((t) => t.status === 'OPEN').length;

  const renderTicketCard = (t) => {
    const priorityClass =
      (t.priority === 'HIGH' || t.priority === 'URGENT') ? 'high-priority'
        : (t.priority === 'MEDIUM') ? 'med-priority' : 'low-priority';

    // Get only valid next steps for this specific ticket's status
    const availableOptions = statusFlow[t.status] || [];

    return (
      <div key={t.id} className={`ticket-item ${priorityClass}`}>
        <div className="ticket-header">
          <span className="ticket-title">{t.title}</span>
          <div className="header-actions">
            <span className="badge">{t.status}</span>
            {role === 'OPERATOR' && (
              <button onClick={() => handleDelete(t.id)} className="btn-delete">Delete</button>
            )}
          </div>
        </div>
        <p className="ticket-meta">
          <strong>Vehicle:</strong> {t.vehicle_id} | <strong>Priority:</strong> {t.priority}
        </p>
        
        {role === 'OPERATOR' && (
          <div className="status-row">
            {availableOptions.length > 0 ? (
              <>
                <select
                  value={statusDrafts[t.id] || t.status}
                  onChange={(e) => handleStatusDraftChange(t.id, e.target.value)}
                >
                  <option value={t.status}>{t.status} (Current)</option>
                  {availableOptions.map((status) => (
                    <option key={status} value={status}>{status}</option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn-status"
                  onClick={() => handleStatusUpdate(t)}
                  disabled={updatingTicketId === t.id}
                >
                  {updatingTicketId === t.id ? 'Updating...' : 'Update Status'}
                </button>
              </>
            ) : (
              <span className="status-locked">Status Finalized</span>
            )}
          </div>
        )}
        
        <p className="ticket-desc">{t.description}</p>
        <small className="ticket-date">{new Date(t.created_at).toLocaleString()}</small>
      </div>
    );
  };

  return (
    <div className="container">
      <header className="app-header">
        <div>
          <h1>Logistics Support</h1>
          <p className="subtitle">
            Current mode: <strong>{role === 'OPERATOR' ? 'Operator dashboard' : 'Driver dashboard'}</strong>
          </p>
        </div>
        <div className="role-switcher">
          <button
            className={role === 'DRIVER' ? 'active' : ''}
            onClick={() => setRole('DRIVER')}
          >
            Driver View
          </button>
          <button
            className={role === 'OPERATOR' ? 'active' : ''}
            onClick={() => setRole('OPERATOR')}
          >
            Operator View
          </button>
        </div>
      </header>

      <main className="dashboard">
        {role === 'DRIVER' && (
          <>
            <section className="card">
              <h2>Submit New Ticket</h2>
              <form onSubmit={handleSubmit} className="ticket-form">
                <input
                  name="title"
                  placeholder="Issue Title"
                  value={formData.title}
                  onChange={handleChange}
                  required
                />
                <input
                  name="vehicle_id"
                  placeholder="Vehicle ID"
                  value={formData.vehicle_id}
                  onChange={handleChange}
                  required
                />
                <div className="row">
                  <div className="field-group">
                    <label>Category</label>
                    <select name="category_id" value={formData.category_id} onChange={handleChange}>
                      {categories.map((c) => (
                        <option key={c.id} value={c.id}>{c.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="field-group">
                    <label>Priority</label>
                    <select name="priority" value={formData.priority} onChange={handleChange}>
                      {priorities.map((p) => (
                        <option key={p.id} value={p.code}>{p.label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <textarea
                  name="description"
                  placeholder="Details..."
                  value={formData.description}
                  onChange={handleChange}
                  required
                />
                <button type="submit" className="btn-primary">Send to Dispatch</button>
              </form>
            </section>

            <aside className="card side-card">
              <h2>Driver Snapshot</h2>
              <p><strong>My open tickets:</strong> {driverTickets.length}</p>
              <p><strong>Current creator ID:</strong> {formData.creator_id}</p>
              <p className="hint">Login is not wired yet, so this uses a temporary creator ID.</p>
            </aside>
          </>
        )}

        {role === 'OPERATOR' && (
          <section className="operator-grid">
            <article className="metric">
              <p className="metric-label">All Tickets</p>
              <p className="metric-value">{tickets.length}</p>
            </article>
            <article className="metric">
              <p className="metric-label">Open</p>
              <p className="metric-value">{openCount}</p>
            </article>
            <article className="metric">
              <p className="metric-label">Urgent</p>
              <p className="metric-value">{urgentCount}</p>
            </article>
          </section>
        )}
      </main>

      <section className="list-section">
        <div className="list-header-row">
          <h2 className="list-title">
            {role === 'OPERATOR' ? 'Operations Overview' : 'My Tickets'}
          </h2>
          
          {role === 'OPERATOR' && (
            <div className="search-bar">
              <input 
                type="text" 
                placeholder="Filter by Vehicle ID..." 
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
          )}
        </div>

        {urgentTickets.length > 0 && (
          <div className="urgent-dashboard">
            <h3 className="zone-label">⚠️ Priority Actions ({urgentTickets.length})</h3>
            <div className="ticket-list">
              {[...urgentTickets].reverse().map(renderTicketCard)}
            </div>
          </div>
        )}

        <div className="standard-zone">
          {urgentTickets.length > 0 && <h3 className="zone-label">General Queue</h3>}
          <div className="ticket-list">
            {[...regularTickets].reverse().map(renderTicketCard)}
          </div>
        </div>
      </section>
    </div>
  );
}

export default App;