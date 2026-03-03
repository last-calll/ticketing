import { useState, useEffect } from 'react';
import api from './api'; // Import the axios instance
import './App.css';

function App() {
  // State for the form inputs
  const [formData, setFormData] = useState({
    driver_name: '',
    vehicle_id: '',
    issue: ''
  });

  // State to store the list of tickets (for the operator view)
  const [tickets, setTickets] = useState([]);

  // Function to fetch all tickets from the backend
  const fetchTickets = async () => {
    try {
      const response = await api.get('/tickets');
      setTickets(response.data);
    } catch (error) {
      console.error("Error fetching tickets:", error);
    }
  };

  // Fetch tickets when the component first loads
  useEffect(() => {
    fetchTickets();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    try {
      // Using your Axios instance to POST data
      const response = await api.post('/create-ticket', formData);
      
      alert(response.data.message);
      
      // Reset form and refresh the list
      setFormData({ driver_name: '', vehicle_id: '', issue: '' });
      fetchTickets(); 
    } catch (error) {
      console.error("Error sending ticket:", error);
      alert("Failed to send ticket. Is the backend running?");
    }
  };

  return (
    <div className="App">
      <header style={{ padding: '20px', backgroundColor: '#282c34', color: 'white', marginBottom: '20px' }}>
        <h1>Logistics Driver Support</h1>
      </header>

      <main style={{ maxWidth: '600px', margin: '0 auto', padding: '0 20px' }}>
        {/* DRIVER SECTION */}
        <section style={{ marginBottom: '40px', border: '1px solid #ddd', padding: '20px', borderRadius: '8px' }}>
          <h2>Submit New Ticket</h2>
          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            <input 
              type="text"
              placeholder="Driver Name" 
              required
              value={formData.driver_name}
              onChange={(e) => setFormData({...formData, driver_name: e.target.value})} 
            />
            <input 
              type="text"
              placeholder="Vehicle ID (e.g., TRUCK-01)" 
              required
              value={formData.vehicle_id}
              onChange={(e) => setFormData({...formData, vehicle_id: e.target.value})} 
            />
            <textarea 
              placeholder="Describe the problem..." 
              required
              rows="4"
              value={formData.issue}
              onChange={(e) => setFormData({...formData, issue: e.target.value})} 
            />
            <button type="submit" style={{ padding: '10px', cursor: 'pointer', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '4px' }}>
              Send to Dispatch
            </button>
          </form>
        </section>

        <hr />

        {/* OPERATOR SECTION (The List) */}
        <section style={{ marginTop: '40px' }}>
          <h2>Active Tickets (Operator View)</h2>
          {tickets.length === 0 ? (
            <p>No issues reported yet.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {tickets.map((t, index) => (
                <div key={index} style={{ textAlign: 'left', padding: '15px', borderLeft: '5px solid #007bff', backgroundColor: '#f9f9f9', borderRadius: '4px' }}>
                  <strong>{t.vehicle_id}</strong> - {t.driver_name}
                  <p style={{ margin: '5px 0 0' }}>{t.issue}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;