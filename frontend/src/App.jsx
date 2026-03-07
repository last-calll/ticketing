import { useState, useEffect } from 'react';
import api from './api';
import './App.css';

function App() {
  const [categories, setCategories] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    vehicle_id: '',
    category_id: 1,
    priority: 'MEDIUM',
    creator_id: 1
  });

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [catRes, tickRes] = await Promise.all([
          api.get('/categories'),
          api.get('/tickets')
        ]);
        setCategories(catRes.data);
        setTickets(tickRes.data);

        if (catRes.data.length > 0) {
          setFormData(prev => ({ ...prev, category_id: catRes.data[0].id }));
        }
      } catch (err) {
        console.error("Initialization error:", err);
      }
    };
    fetchData();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    const finalValue = (name === 'category_id' || name === 'creator_id')
      ? parseInt(value, 10)
      : value;

    setFormData(prev => ({ ...prev, [name]: finalValue }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await api.post('/create-ticket', formData);
      alert("Ticket Sent Successfully! ID: " + response.data.id);

      setFormData(prev => ({
        ...prev,
        title: '',
        description: '',
        vehicle_id: ''
      }));

      const res = await api.get('/tickets');
      setTickets(res.data);
    } catch (err) {
      const errorData = err.response?.data?.detail;
      console.error("Submission Error Details:", errorData);
      alert("Error: " + JSON.stringify(errorData || "Check your console"));
    }
  };

  return (
    <div className="container">
      <header className="app-header">
        <h1>Logistics Driver Support</h1>
      </header>

      <section className="card">
        <h2>Submit New Ticket</h2>
        <form onSubmit={handleSubmit} className="ticket-form">
          <input
            name="title"
            placeholder="Issue Title (e.g., Engine Overheating)"
            value={formData.title}
            onChange={handleChange}
            required
          />

          <input
            name="vehicle_id"
            placeholder="Vehicle ID (e.g. TRUCK-05)"
            value={formData.vehicle_id}
            onChange={handleChange}
            required
          />

          <div className="row">
            <div className="field-group">
              <label>Category</label>
              <select name="category_id" value={formData.category_id} onChange={handleChange}>
                {categories.map(c => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>

            <div className="field-group">
              <label>Priority</label>
              <select name="priority" value={formData.priority} onChange={handleChange}>
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="URGENT">Urgent</option>
              </select>
            </div>
          </div>

          <textarea
            name="description"
            placeholder="Provide specific details about the issue..."
            value={formData.description}
            onChange={handleChange}
            required
          />

          <button type="submit" className="btn-primary">Send to Dispatch</button>
        </form>
      </section>

      <section className="list-section">
        <h2 style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          Recent Tickets ({tickets.length})
        </h2>
        <div className="ticket-list">
          {[...tickets].reverse().map(t => {
            // Assign a class for the colored side-border based on priority
            const priorityClass =
              (t.priority === 'HIGH' || t.priority === 'URGENT') ? 'high-priority' :
              (t.priority === 'MEDIUM') ? 'med-priority' : 'low-priority';

            return (
              <div key={t.id} className={`ticket-item ${priorityClass}`}>
                <div className="ticket-header">
                  <span className="ticket-title">{t.title}</span>
                  <span className="badge">{t.status}</span>
                </div>
                <p className="ticket-meta">
                  <strong>Vehicle:</strong> {t.vehicle_id} | <strong>Priority:</strong> {t.priority}
                </p>
                <p className="ticket-desc">{t.description}</p>
                <small className="ticket-date">
                  Submitted: {new Date(t.created_at).toLocaleString()}
                </small>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}

export default App;