import { useEffect, useState, useRef } from 'react';
import api from './api';
import './App.css';
import { Pie, Bar } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement } from 'chart.js';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement);

function App() {
  const [role, setRole] = useState('OPERATOR');
  const [currentUserId, setCurrentUserId] = useState(1);
  const [tickets, setTickets] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  // Lookup Data
  const [categories, setCategories] = useState([]);

  const ticketsRef = useRef(tickets);
  useEffect(() => {
    ticketsRef.current = tickets;
  }, [tickets]);
  const [priorities, setPriorities] = useState([]);
  const [statuses, setStatuses] = useState([]);
  const [languages, setLanguages] = useState([]);
  const [resolutionTypes, setResolutionTypes] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [drivers, setDrivers] = useState([]);
  const [staffList, setStaffList] = useState([]);

  // UI & Filter State
  const [searchTerm, setSearchTerm] = useState('');
  const [ticketHistories, setTicketHistories] = useState({});
  const [priorityFilter, setPriorityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [unassignedFilter, setUnassignedFilter] = useState(false);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [categoryView, setCategoryView] = useState('overall');
  const [expandedTicketId, setExpandedTicketId] = useState(null);
  const [expandedDetailsId, setExpandedDetailsId] = useState(null);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [editingCommentId, setEditingCommentId] = useState(null);
  const [editingCommentBody, setEditingCommentBody] = useState('');

  const [currentPage, setCurrentPage] = useState(1);
  const TICKETS_PER_PAGE = 50;

  // SOP Document State
  const [sopDocuments, setSopDocuments] = useState([]);
  const [documentCategories, setDocumentCategories] = useState([]);
  const [uploadFiles, setUploadFiles] = useState([]);
  const [docCategoryInput, setDocCategoryInput] = useState('');
  const [isUploadingDoc, setIsUploadingDoc] = useState(false);

  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isGeneratingAI, setIsGeneratingAI] = useState(false);
  const [createFormData, setCreateFormData] = useState({
    vehicle_id: '',
    driver_id: '',
    ticket_category_id: '',
    priority_level_id: '',
    original_message_lang_id: '',
    title: '',
    description: '',
    original_message: '',
    ai_suggestion: '',
    staff_id: currentUserId,
  });

  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editFormData, setEditFormData] = useState({
    id: null,
    staff_id: currentUserId,
    ticket_category_id: '',
    priority_level_id: '',
    resolution_type_id: '',
    ai_suggestion: '',
    resolution_notes: '',
    operator_id: '',
  });

  const [isResolveModalOpen, setIsResolveModalOpen] = useState(false);
  const [resolveFormData, setResolveFormData] = useState({
    id: null,
    resolution_type_id: '',
    resolution_notes: '',
  });

  const refreshTickets = async () => {
    try {
      const res = await api.get('/tickets');
      setTickets(res.data);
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

  const fetchTicketHistory = async (ticketId) => {
    try {
      const res = await api.get(`/tickets/${ticketId}/history`);
      setTicketHistories(prev => ({
        ...prev,
        [ticketId]: res.data
      }));
    } catch (err) {
      console.error(`Error fetching history for ticket ${ticketId}:`, err);
    }
  };

  const toggleDetails = async (ticketId) => {
    if (expandedDetailsId === ticketId) {
      setExpandedDetailsId(null);
    } else {
      setExpandedDetailsId(ticketId);
      await fetchTicketHistory(ticketId);
    }
  };

  const refreshTicketHistoryIfExpanded = (ticketId) => {
    if (expandedDetailsId === ticketId) {
      fetchTicketHistory(ticketId);
    }
  };

  const fetchSopDocuments = async () => {
    try {
      const res = await api.get('/admin/documents');
      setSopDocuments(res.data);
    } catch (err) {
      console.error('Error fetching documents:', err);
    }
  };

  const fetchDocumentCategories = async () => {
    try {
      const res = await api.get('/document-categories');
      setDocumentCategories(res.data);
    } catch (err) {
      console.error('Error fetching document categories:', err);
    }
  };

  const handleDocUpload = async (e) => {
    e.preventDefault();
    if (uploadFiles.length === 0) {
      alert('Please select at least one PDF file to upload.');
      return;
    }
    const formData = new FormData();
    uploadFiles.forEach((file) => {
      formData.append('files', file);
    });
    formData.append('uploaded_by_staff_id', currentUserId);
    if (docCategoryInput) {
      formData.append('document_category_id', parseInt(docCategoryInput));
    }

    try {
      setIsUploadingDoc(true);
      await api.post('/admin/upload-pdf', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      alert('Documents uploaded successfully. They are still being processed in the background.');
      setUploadFiles([]);
      setDocCategoryInput('');
      const fileInput = document.getElementById('document-file-input');
      if (fileInput) fileInput.value = '';
      fetchSopDocuments();
    } catch (err) {
      alert('Failed to upload document: ' + (err?.response?.data?.detail || err.message));
    } finally {
      setIsUploadingDoc(false);
    }
  };

  const handleDocDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    try {
      await api.delete(`/admin/documents/${id}`);
      fetchSopDocuments();
    } catch (err) {
      alert('Failed to delete document: ' + (err?.response?.data?.detail || err.message));
    }
  };

  const fetchReferenceData = async () => {
    try {
      const [catRes, prioRes, statRes, langRes, resTypeRes, vehRes, drvRes, stfRes] = await Promise.all([
        api.get('/categories'),
        api.get('/priorities'),
        api.get('/statuses'),
        api.get('/languages'),
        api.get('/resolution-types'),
        api.get('/vehicles'),
        api.get('/drivers'),
        api.get('/staff')
      ]);
      setCategories(catRes.data);
      setPriorities(prioRes.data);
      setStatuses(statRes.data);
      setLanguages(langRes.data);
      setResolutionTypes(resTypeRes.data);
      setVehicles(vehRes.data);
      setDrivers(drvRes.data);
      setStaffList(stfRes.data);
    } catch (err) {
      console.error('Error fetching reference data:', err);
    }
  };

  useEffect(() => {
    refreshTickets();
    fetchReferenceData();
  }, []);

  // Sync current user with role whenever staffList or role changes
  useEffect(() => {
    if (staffList.length > 0) {
      const currentUser = staffList.find(s => s.id === currentUserId);
      if (!currentUser || currentUser.role !== role.toUpperCase()) {
        const correctRoleStaff = staffList.filter(s => s.role === role.toUpperCase());
        if (correctRoleStaff.length > 0) {
          setCurrentUserId(correctRoleStaff[0].id);
        }
      }
    }
  }, [staffList, role, currentUserId]);

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const res = await api.get('/tickets');
        const incoming = res.data || [];
        const prevTickets = ticketsRef.current;
        if (prevTickets && prevTickets.length > 0) {
          const newTickets = incoming.filter(
            (newT) => !prevTickets.some((oldT) => oldT.id === newT.id)
          );
          if (newTickets.length > 0) {
            const msg = newTickets.length === 1
              ? `New ticket created!\nTitle: ${newTickets[0].title || 'N/A'}`
              : `${newTickets.length} new tickets created!`;
            alert(msg);
            if (role.toUpperCase() === 'MANAGER') {
              fetchAnalytics();
            }
          }

          const newlyAssigned = incoming.filter(
            (newT) => newT.operator?.id === currentUserId && prevTickets.some((oldT) => oldT.id === newT.id && oldT.operator?.id !== currentUserId)
          );
          if (newlyAssigned.length > 0) {
            const msg = newlyAssigned.length === 1
              ? `You have been assigned to Ticket "${newlyAssigned[0].title || 'Untitled'}"`
              : `You have been assigned to ${newlyAssigned.length} new tickets!`;
            alert(`${msg}`);
          }
        }
        setTickets(incoming);
      } catch (err) {
        console.error('Error polling tickets:', err);
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [role]);

  useEffect(() => {
    if (role.toUpperCase() === 'MANAGER') {
      fetchAnalytics();
      fetchSopDocuments();
      fetchDocumentCategories();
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
        staff_id: currentUserId,
      });
      setComments([...comments, res.data]);
      setNewComment('');
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to add comment.');
    }
  };

  const handleEditComment = async (ticketId, commentId) => {
    try {
      const res = await api.patch(`/tickets/${ticketId}/comments/${commentId}`, {
        body: editingCommentBody
      });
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
      setTickets(tickets.map(t => t.id === ticketId ? { ...t, comments: (t.comments || []).filter(c => c.id !== commentId) } : t));
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to delete comment.');
    }
  };

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.post('/tickets', {
        vehicle_id: parseInt(createFormData.vehicle_id),
        driver_id: parseInt(createFormData.driver_id),
        ticket_category_id: parseInt(createFormData.ticket_category_id),
        priority_level_id: parseInt(createFormData.priority_level_id),
        status_id: statuses.find(s => s.name.toUpperCase() === 'CREATED')?.id,
        original_message_lang_id: parseInt(createFormData.original_message_lang_id),
        title: createFormData.title,
        description: createFormData.description,
        original_message: createFormData.description,
        ai_suggestion: createFormData.ai_suggestion || null,
        staff_id: currentUserId
      });
      setIsCreateModalOpen(false);
      setCreateFormData({
        vehicle_id: '', driver_id: '', ticket_category_id: '', priority_level_id: '',
        original_message_lang_id: '', title: '', description: '', original_message: '', ai_suggestion: '', staff_id: currentUserId
      });
      refreshTickets();
    } catch (err) {
      alert('Failed to create ticket: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const handleGenerateAI = async () => {
    if (!createFormData.title || !createFormData.description || !createFormData.ticket_category_id || !createFormData.priority_level_id) {
      alert("Please fill in Category, Priority, Title, and Description first.");
      return;
    }
    setIsGeneratingAI(true);
    try {
      const res = await api.post('/tickets/ai-suggestion', {
        title: createFormData.title,
        description: createFormData.description,
        ticket_category_id: parseInt(createFormData.ticket_category_id),
        priority_level_id: parseInt(createFormData.priority_level_id)
      });
      setCreateFormData(prev => ({ ...prev, ai_suggestion: res.data.ai_suggestion }));
    } catch (err) {
      alert('Failed to generate AI suggestion: ' + (err?.response?.data?.detail || err.message));
    } finally {
      setIsGeneratingAI(false);
    }
  };

  const openEditModal = (t) => {
    setEditFormData({
      id: t.id,
      staff_id: currentUserId,
      ticket_category_id: t.ticket_category_id || '',
      priority_level_id: t.priority_level_id || '',
      resolution_type_id: t.resolution_type_id || '',
      ai_suggestion: t.ai_suggestion || '',
      resolution_notes: t.resolution_notes || '',
      operator_id: t.operator ? t.operator.id : '',
      title: t.title || '',
      description: t.description || '',
      status_id: t.status_id || '',
    });
    setIsEditModalOpen(true);
  };

  const handleStatusChange = async (ticketId, newStatusId) => {
    try {
      await api.patch(`/tickets/${ticketId}`, { status_id: parseInt(newStatusId), staff_id: currentUserId });
      refreshTickets();
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to update status');
    }
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = { staff_id: currentUserId };
      if (editFormData.ticket_category_id) payload.ticket_category_id = parseInt(editFormData.ticket_category_id);
      if (editFormData.priority_level_id) payload.priority_level_id = parseInt(editFormData.priority_level_id);

      if (editFormData.title !== '') payload.title = editFormData.title;
      if (editFormData.description !== '') payload.description = editFormData.description;
      if (editFormData.status_id) payload.status_id = parseInt(editFormData.status_id);
      if (editFormData.ai_suggestion !== undefined && editFormData.ai_suggestion !== null) payload.ai_suggestion = editFormData.ai_suggestion;

      payload.operator_id = editFormData.operator_id ? parseInt(editFormData.operator_id) : null;

      await api.patch(`/tickets/${editFormData.id}`, payload);

      if (editFormData.resolution_notes !== undefined && editFormData.resolution_notes !== '') {
        await api.patch(`/tickets/${editFormData.id}/resolve`, {
          resolution_type_id: parseInt(editFormData.resolution_type_id),
          resolution_notes: editFormData.resolution_notes,
          staff_id: currentUserId
        });
      }

      setIsEditModalOpen(false);
      refreshTickets();
      refreshTicketHistoryIfExpanded(editFormData.id);
    } catch (err) {
      alert('Failed to update ticket: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const openResolveModal = (t) => {
    setResolveFormData({
      id: t.id,
      resolution_type_id: t.resolution_type_id || '',
      resolution_notes: t.resolution_notes || ''
    });
    setIsResolveModalOpen(true);
  };

  const handleResolveSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.patch(`/tickets/${resolveFormData.id}/resolve`, {
        resolution_type_id: parseInt(resolveFormData.resolution_type_id),
        resolution_notes: resolveFormData.resolution_notes,
        staff_id: currentUserId
      });
      setIsResolveModalOpen(false);
      refreshTickets();
      refreshTicketHistoryIfExpanded(resolveFormData.id);
    } catch (err) {
      alert('Failed to resolve ticket: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const handleReopenTicket = async (ticketId) => {
    try {
      const inProgressId = statuses.find(s => s.name.toUpperCase() === 'IN PROGRESS')?.id || 2;
      await api.patch(`/tickets/${ticketId}`, { status_id: inProgressId, staff_id: currentUserId });
      refreshTickets();
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to reopen ticket: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const handleClaimOperator = async (ticketId) => {
    try {
      const inProgressId = statuses.find(s => s.name.toUpperCase() === 'IN PROGRESS')?.id || 2;
      await api.patch(`/tickets/${ticketId}`, { operator_id: currentUserId, status_id: inProgressId, staff_id: currentUserId });
      refreshTickets();
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to claim ticket as operator: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const handleDropOperator = async (ticketId) => {
    if (!window.confirm("Are you sure you want to drop this ticket?")) return;
    try {
      await api.patch(`/tickets/${ticketId}`, { operator_id: null, staff_id: currentUserId });
      refreshTickets();
      refreshTicketHistoryIfExpanded(ticketId);
    } catch (err) {
      alert('Failed to drop/remove operator: ' + (err?.response?.data?.detail?.[0]?.msg || err.message));
    }
  };

  const displayedTickets = tickets.filter((t) => {
    const searchTarget = [t.id, t.title, t.vehicle?.license_plate, t.driver?.full_name].join(' ');
    if (searchTerm && !searchTarget.toLowerCase().includes(searchTerm.toLowerCase())) return false;
    if (priorityFilter && t.priority?.code !== priorityFilter) return false;
    if (statusFilter && t.status?.name !== statusFilter) return false;
    if (dateFrom && new Date(t.created_at) < new Date(dateFrom)) return false;
    if (dateTo) {
      const endOfDay = new Date(dateTo);
      endOfDay.setHours(23, 59, 59, 999);
      if (new Date(t.created_at) > endOfDay) return false;
    }
    if (unassignedFilter && t.operator) return false;
    return true;
  });

  useEffect(() => {
    setCurrentPage(1);
  }, [searchTerm, priorityFilter, statusFilter, dateFrom, dateTo, unassignedFilter, role]);

  const activeTickets = displayedTickets.filter(t => t.status?.name?.toUpperCase() !== 'RESOLVED' && t.status?.name?.toUpperCase() !== 'CLOSED');
  const completedTickets = displayedTickets.filter(t => t.status?.name?.toUpperCase() === 'RESOLVED' || t.status?.name?.toUpperCase() === 'CLOSED');

  let myTickets = [];
  let generalTickets = [];
  let myCompletedTickets = [];
  let generalCompletedTickets = [];

  if (role.toUpperCase() === 'OPERATOR') {
    myTickets = activeTickets.filter(t => t.operator?.id === currentUserId);
    myCompletedTickets = completedTickets.filter(t => t.operator?.id === currentUserId);
    generalTickets = activeTickets.filter(t => !t.operator);
    generalCompletedTickets = completedTickets.filter(t => t.operator?.id !== currentUserId);
  } else {
    generalTickets = activeTickets;
    generalCompletedTickets = completedTickets;
  }

  const urgentTickets = generalTickets.filter(t => t.priority?.code === 'URGENT' || t.priority?.code === 'HIGH');
  const regularTickets = generalTickets.filter(t => t.priority?.code !== 'URGENT' && t.priority?.code !== 'HIGH');

  const renderTicketCard = (t) => {
    let borderColor = '#10b981';
    if (t.priority?.code === 'URGENT') borderColor = '#ef4444';
    else if (t.priority?.code === 'HIGH') borderColor = '#f97316';
    else if (t.priority?.code === 'MEDIUM') borderColor = '#eab308';

    const currentStatusDisplay = t.status?.name || 'OPEN';
    const currentStatus = currentStatusDisplay.toUpperCase();
    const shortTitle = t.title ? (t.title.length > 40 ? t.title.substring(0, 40) + '...' : t.title) : 'Untitled Problem';

    return (
      <div key={t.id} className="ticket-item" style={{ borderLeft: `5px solid ${borderColor}` }}>
        <div className="ticket-header">
          <span className="ticket-title" title={t.title}>{shortTitle}</span>
          <div className="header-actions" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>

            {(role.toUpperCase() === 'MANAGER' || t.operator?.id === currentUserId) ? (
              <select
                value={t.status?.id || ''}
                onChange={(e) => handleStatusChange(t.id, e.target.value)}
                style={{ padding: '6px 10px', borderRadius: '4px', border: 'none', fontSize: '0.85em', fontWeight: 'bold', background: '#e2e8f0', color: '#475569', cursor: 'pointer', outline: 'none' }}
              >
                {statuses.filter(s => s.name.toUpperCase() !== 'RESOLVED' && s.name.toUpperCase() !== 'CLOSED').map(s => <option key={s.id} value={s.id}>{s.name.toUpperCase()}</option>)}
              </select>
            ) : (
              <span className="badge">{currentStatusDisplay}</span>
            )}

            {role.toUpperCase() !== 'MANAGER' && !t.operator && currentStatus !== 'CLOSED' && currentStatus !== 'RESOLVED' && (
              <button onClick={() => handleClaimOperator(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#8b5cf6', color: 'white', border: 'none' }}>Claim Operator</button>
            )}
            {role.toUpperCase() !== 'MANAGER' && t.operator && t.operator.id === currentUserId && (
              <button onClick={() => handleDropOperator(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#ef4444', color: 'white', border: 'none', whiteSpace: 'nowrap' }}>Drop Ticket</button>
            )}
            {role.toUpperCase() === 'MANAGER' && t.operator && (
              <button onClick={() => handleDropOperator(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#ef4444', color: 'white', border: 'none', whiteSpace: 'nowrap' }}>Remove Operator</button>
            )}

            {(role.toUpperCase() === 'MANAGER' || t.operator?.id === currentUserId) && (
              <button onClick={() => openEditModal(t)} className="btn-status" style={{ marginLeft: '10px' }}>Edit</button>
            )}

            {(role.toUpperCase() === 'MANAGER' || t.operator?.id === currentUserId) && currentStatus !== 'CLOSED' && currentStatus !== 'RESOLVED' && (
              <button onClick={() => openResolveModal(t)} className="btn-status" style={{ marginLeft: '5px', background: '#10b981', color: 'white', border: 'none' }}>Resolve</button>
            )}
            {(role.toUpperCase() === 'MANAGER' || t.operator?.id === currentUserId) && currentStatus === 'RESOLVED' && (
              <button onClick={() => handleReopenTicket(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#f5a623', color: 'white', border: 'none' }}>Unresolve</button>
            )}

            {role.toUpperCase() === 'MANAGER' && (
              <button onClick={() => handleDelete(t.id)} className="btn-delete" style={{ marginLeft: '5px' }}>Delete</button>
            )}
            {role !== 'MANAGER' && t.operator && t.operator.id === 1 && (
              <button onClick={() => handleDropOperator(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#ef4444', color: 'white', border: 'none' }}>Drop Ticket</button>
            )}
            {role === 'MANAGER' && t.operator && (
              <button onClick={() => handleDropOperator(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#ef4444', color: 'white', border: 'none' }}>Remove Operator</button>
            )}

            <button onClick={() => openEditModal(t)} className="btn-status" style={{ marginLeft: '10px' }}>Edit</button>

            {currentStatus !== 'CLOSED' && currentStatus !== 'RESOLVED' && (
              <button onClick={() => openResolveModal(t)} className="btn-status" style={{ marginLeft: '5px', background: '#10b981', color: 'white', border: 'none' }}>Resolve</button>
            )}
            {currentStatus === 'RESOLVED' && (
              <button onClick={() => handleReopenTicket(t.id)} className="btn-status" style={{ marginLeft: '5px', background: '#f5a623', color: 'white', border: 'none' }}>Unresolve</button>
            )}

            <button onClick={() => handleDelete(t.id)} className="btn-delete" style={{ marginLeft: '5px' }}>Delete</button>
          </div>
        </div>
        <p className="ticket-meta"><strong>Vehicle:</strong> {t.vehicle?.license_plate || 'Unknown'} | <strong>Priority:</strong> {t.priority?.label} {role.toUpperCase() === 'MANAGER' && t.operator && ` | Operator: ${t.operator.full_name}`}</p>

        <div className="ticket-actions" style={{ marginTop: '10px', paddingTop: '10px', borderTop: '1px solid #eee', display: 'flex', gap: '10px' }}>
          <button onClick={() => toggleComments(t.id)} className="btn-status">
            {expandedTicketId === t.id ? 'Hide Comments' : 'View Comments'}
          </button>
          <button onClick={() => toggleDetails(t.id)} className="btn-status" style={{ background: '#4a90e2', color: 'white', border: 'none' }}>
            {expandedDetailsId === t.id ? 'Hide Details' : 'View Details'}
          </button>
        </div>

        {expandedDetailsId === t.id && (
          <div className="details-section" style={{ marginTop: '15px', padding: '15px', backgroundColor: '#f8fafc', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.9em', color: '#333' }}>
            <h4 style={{ margin: '0 0 15px 0', color: '#1e293b' }}>Comprehensive Information</h4>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '15px', marginBottom: '15px' }}>
              <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                <h5 style={{ margin: '0 0 8px 0', borderBottom: '1px solid #f1f5f9', paddingBottom: '4px', color: '#475569' }}>Classification</h5>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div><strong>Title:</strong> {t.title || 'None'}</div>
                  <div><strong>Status:</strong> {t.status ? `${t.status.name}` : 'None'}</div>
                  <div><strong>Priority:</strong> {t.priority ? t.priority.label : 'None'}</div>
                  <div><strong>Category:</strong> {t.category ? `${t.category.name}` : 'None'}</div>
                  <div><strong>Orig. Language:</strong> {t.original_message_lang ? t.original_message_lang.name : 'None'}</div>
                  <div><strong>Source:</strong> {t.source === 'TELEGRAM' ? 'Telegram Bot' : 'Web Dashboard'}</div>
                </div>
              </div>

              <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                <h5 style={{ margin: '0 0 8px 0', borderBottom: '1px solid #f1f5f9', paddingBottom: '4px', color: '#475569' }}>Entities Involved</h5>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div><strong>Vehicle:</strong> {t.vehicle ? `${t.vehicle.license_plate} (${t.vehicle.make_model})` : 'None'}</div>
                  <div><strong>Driver:</strong> {t.driver ? t.driver.full_name : 'None'}</div>
                  <div><strong>Contact:</strong> {t.driver ? `${t.driver.phone_number || 'No Phone'}` : 'None'}</div>
                  <div><strong>Operator:</strong> {t.operator ? t.operator.full_name : 'Unassigned'}</div>
                </div>
              </div>

              <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                <h5 style={{ margin: '0 0 8px 0', borderBottom: '1px solid #f1f5f9', paddingBottom: '4px', color: '#475569' }}>Timeline & Resolution</h5>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div><strong>Reported:</strong> {t.created_at ? new Date(t.created_at).toLocaleString() : 'None'}</div>
                  <div><strong>Updated:</strong> {t.updated_at ? new Date(t.updated_at).toLocaleString() : 'None'}</div>
                  <div><strong>Res. Type:</strong> {t.resolution_type ? `${t.resolution_type.name}` : 'None'}</div>
                </div>
              </div>
            </div>

            <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0', marginBottom: '10px' }}>
              <h5 style={{ margin: '0 0 8px 0', color: '#475569' }}>Original Message</h5>
              <p style={{ margin: 0 }}>{t.original_message || 'None'}</p>
            </div>

            <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0', marginBottom: '10px' }}>
              <h5 style={{ margin: '0 0 8px 0', color: '#475569' }}>Description</h5>
              <p style={{ margin: 0 }}>{t.description || 'None'}</p>
            </div>

            <div style={{ background: '#f0fdf4', padding: '12px', borderRadius: '6px', border: '1px solid #bbf7d0', marginBottom: '10px' }}>
              <h5 style={{ margin: '0 0 8px 0', color: '#166534' }}>AI Insight</h5>
              <p style={{ margin: 0, color: '#15803d' }}>{t.ai_suggestion || 'None'}</p>
            </div>

            <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0', marginBottom: '10px' }}>
              <h5 style={{ margin: '0 0 8px 0', color: '#475569' }}>Resolution Notes</h5>
              <p style={{ margin: 0 }}>{t.resolution_notes || 'None'}</p>
            </div>

            <div style={{ background: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
              <h5 style={{ margin: '0 0 8px 0', color: '#475569' }}>Attachments</h5>
              {t.attachments && t.attachments.length > 0 ? (
                <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginTop: '10px' }}>
                  {t.attachments.map((a) => {
                    const apiUrl = import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.hostname}:8000`;
                    const s3Url = `${apiUrl}/tickets/attachments/${a.id}/download`;

                    const isImage = a.file_type && a.file_type.startsWith('image/');
                    const isVideo = a.file_type && a.file_type.startsWith('video/');
                    const isAudio = a.file_type && (a.file_type.startsWith('audio/') || a.file_name.endsWith('.ogg') || a.file_name.endsWith('.mp3') || a.file_name.endsWith('.wav'));

                    return (
                      <div key={a.id} style={{ display: 'flex', flexDirection: 'column', gap: '5px', padding: '10px', border: '1px solid #e2e8f0', borderRadius: '6px', background: '#f8fafc', width: '200px' }}>
                        {isImage ? (
                          <a href={s3Url} target="_blank" rel="noreferrer">
                            <img src={s3Url} alt={a.file_name} style={{ width: '100%', height: '120px', objectFit: 'cover', borderRadius: '4px' }} />
                          </a>
                        ) : isVideo ? (
                          <video src={s3Url} controls style={{ width: '100%', height: '120px', borderRadius: '4px', backgroundColor: '#000' }} />
                        ) : isAudio ? (
                          <div style={{ width: '100%', height: '120px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: '#e2e8f0', borderRadius: '4px', padding: '5px' }}>
                            <span style={{ fontSize: '0.85em', color: '#475569', marginBottom: '8px', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap', width: '100%', textAlign: 'center' }} title={a.file_name}>🎵 Audio</span>
                            <audio src={s3Url} controls style={{ width: '100%', height: '32px' }} />
                            <a href={s3Url} target="_blank" rel="noreferrer" download style={{ fontSize: '0.75em', marginTop: '6px', color: '#3b82f6', textDecoration: 'underline' }}>Download</a>
                          </div>
                        ) : (
                          <div style={{ width: '100%', height: '120px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: '#e2e8f0', borderRadius: '4px', padding: '10px' }}>
                            <span style={{ fontSize: '1.5em' }}>📄</span>
                            <span style={{ fontSize: '0.8em', color: '#475569', margin: '4px 0', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap', width: '100%', textAlign: 'center' }} title={a.file_name}>{a.file_name}</span>
                            <a href={s3Url} target="_blank" rel="noreferrer" download style={{ fontSize: '0.75em', color: '#3b82f6', textDecoration: 'underline' }}>Download</a>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div style={{ color: '#64748b' }}>None</div>
              )}
            </div>

            <div style={{ marginTop: '20px', borderTop: '1px solid #e2e8f0', paddingTop: '15px' }}>
              <h5 style={{ margin: '0 0 15px 0', color: '#475569', display: 'flex', alignItems: 'center', gap: '8px' }}>
                Ticket History Timeline
              </h5>

              {(!ticketHistories[t.id] || ticketHistories[t.id].length === 0) ? (
                <div style={{ color: '#64748b', fontStyle: 'italic', fontSize: '0.9em' }}>No history records yet.</div>
              ) : (
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px',
                  position: 'relative',
                  paddingLeft: '20px',
                  borderLeft: '2px solid #cbd5e1',
                  marginLeft: '10px',
                  marginTop: '10px'
                }}>
                  {ticketHistories[t.id].map((h) => {
                    const eventName = h.event_type?.name || 'EVENT';
                    const payload = h.event_payload || {};
                    let title = eventName;
                    let color = '#4a90e2';
                    let bg = '#eff6ff';
                    let border = '#bfdbfe';
                    let icon = '';
                    let description = null;

                    if (eventName === 'TICKET_CREATED') {
                      title = 'Ticket Created';
                      color = '#10b981';
                      bg = '#ecfdf5';
                      border = '#a7f3d0';
                      icon = '';

                      const catName = categories.find(c => String(c.id) === String(payload.ticket_category_id))?.name || `Category #${payload.ticket_category_id}`;
                      const prioLabel = priorities.find(p => String(p.id) === String(payload.priority_level_id))?.label || `Priority #${payload.priority_level_id}`;
                      const statusName = statuses.find(s => String(s.id) === String(payload.status_id))?.name || `Status #${payload.status_id}`;

                      const vehicleObj = vehicles.find(v => String(v.id) === String(payload.vehicle_id));
                      const vehicleName = vehicleObj
                        ? `${vehicleObj.license_plate} (${vehicleObj.make_model})`
                        : `Vehicle #${payload.vehicle_id}`;

                      const driverObj = drivers.find(d => String(d.id) === String(payload.driver_id));
                      const driverName = driverObj?.full_name || `Driver #${payload.driver_id}`;

                      description = (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '6px', fontSize: '0.85em' }}>
                          <div><strong>Vehicle:</strong> {vehicleName}</div>
                          <div><strong>Driver:</strong> {driverName}</div>
                          <div><strong>Category:</strong> {catName}</div>
                          <div><strong>Priority:</strong> {prioLabel}</div>
                          <div><strong>Status:</strong> {statusName}</div>
                          {payload.ai_suggestion && (
                            <div style={{
                              marginTop: '6px',
                              padding: '8px',
                              background: '#f0fdf4',
                              border: '1px solid #bbf7d0',
                              borderRadius: '4px',
                              color: '#166534'
                            }}>
                              <strong>AI Suggestion:</strong> {payload.ai_suggestion}
                            </div>
                          )}
                        </div>
                      );
                    } else if (eventName === 'STATUS_CHANGED') {
                      title = 'Status Updated';
                      color = '#f59e0b';
                      bg = '#fffbeb';
                      border = '#fde68a';
                      icon = '';

                      if (payload.old_status_id !== undefined && payload.new_status_id !== undefined) {
                        const oldName = statuses.find(s => String(s.id) === String(payload.old_status_id))?.name || `Status #${payload.old_status_id}`;
                        const newName = statuses.find(s => String(s.id) === String(payload.new_status_id))?.name || `Status #${payload.new_status_id}`;
                        description = (
                          <div style={{ fontSize: '0.85em', marginTop: '4px' }}>
                            Status transitioned from <span style={{ textDecoration: 'line-through', color: '#64748b' }}>{oldName}</span> to <strong>{newName}</strong>.
                          </div>
                        );
                      }
                    } else if (eventName === 'COMMENT_ADDED') {
                      title = 'Comment Added';
                      color = '#10b981';
                      bg = '#f0fdf4';
                      border = '#bbf7d0';
                      icon = '💬';
                      description = (
                        <div style={{ fontSize: '0.9em', marginTop: '4px', fontStyle: 'italic', color: '#334155' }}>
                          "{payload.body}"
                        </div>
                      );
                    } else if (eventName === 'ASSIGNED') {
                      title = 'AI Suggestion Generated';
                      color = '#8b5cf6';
                      bg = '#f5f3ff';
                      border = '#ddd6fe';
                      icon = '👥';

                      const fieldName = 'Operator';
                      const oldStaffName = payload.old_staff_id ? (staffList.find(s => String(s.id) === String(payload.old_staff_id))?.full_name || `Staff #${payload.old_staff_id}`) : 'Unassigned';
                      const newStaffName = payload.new_staff_id ? (staffList.find(s => String(s.id) === String(payload.new_staff_id))?.full_name || `Staff #${payload.new_staff_id}`) : 'Unassigned';

                      description = (
                        <div style={{ fontSize: '0.85em', marginTop: '4px' }}>
                          {fieldName} changed from <strong>{oldStaffName}</strong> to <strong>{newStaffName}</strong>.
                        </div>
                      );
                    } else if (eventName === 'COMMENT_DELETED') {
                      title = 'Comment Deleted';
                      color = '#ef4444';
                      bg = '#fef2f2';
                      border = '#fee2e2';
                      icon = '🗑️';
                      description = (
                        <div style={{ fontSize: '0.85em', marginTop: '4px', color: '#991b1b' }}>
                          Deleted comment #{payload.comment_id}: <span style={{ textDecoration: 'line-through' }}>"{payload.body}"</span>
                        </div>
                      );
                    } else if (eventName === 'TICKET_MODIFIED') {
                      title = 'Ticket Modified';
                      color = '#64748b';
                      bg = '#f8fafc';
                      border = '#e2e8f0';
                      icon = '';

                      const updatesList = [];
                      if (payload.updates) {
                        Object.entries(payload.updates).forEach(([key, val]) => {
                          let oldValStr = String(val.old);
                          let newValStr = String(val.new);
                          if (key === 'ticket_category_id') {
                            oldValStr = categories.find(c => String(c.id) === String(val.old))?.name || `Category #${val.old}`;
                            newValStr = categories.find(c => String(c.id) === String(val.new))?.name || `Category #${val.new}`;
                          } else if (key === 'priority_level_id') {
                            oldValStr = priorities.find(p => String(p.id) === String(val.old))?.label || `Priority #${val.old}`;
                            newValStr = priorities.find(p => String(p.id) === String(val.new))?.label || `Priority #${val.new}`;
                          } else if (key === 'status_id') {
                            oldValStr = statuses.find(s => String(s.id) === String(val.old))?.name || `Status #${val.old}`;
                            newValStr = statuses.find(s => String(s.id) === String(val.new))?.name || `Status #${val.new}`;
                          } else if (key === 'vehicle_id') {
                            const oldVeh = vehicles.find(v => String(v.id) === String(val.old));
                            const newVeh = vehicles.find(v => String(v.id) === String(val.new));
                            oldValStr = oldVeh ? `${oldVeh.license_plate} (${oldVeh.make_model})` : `Vehicle #${val.old}`;
                            newValStr = newVeh ? `${newVeh.license_plate} (${newVeh.make_model})` : `Vehicle #${val.new}`;
                          } else if (key === 'driver_id') {
                            oldValStr = drivers.find(d => String(d.id) === String(val.old))?.full_name || `Driver #${val.old}`;
                            newValStr = drivers.find(d => String(d.id) === String(val.new))?.full_name || `Driver #${val.new}`;
                          } else if (key === 'operator_id') {
                            oldValStr = val.old ? (staffList.find(s => String(s.id) === String(val.old))?.full_name || `Staff #${val.old}`) : 'Unassigned';
                            newValStr = val.new ? (staffList.find(s => String(s.id) === String(val.new))?.full_name || `Staff #${val.new}`) : 'Unassigned';
                          }
                          const cleanKey = key.replace('_id', '').replace('_', ' ');
                          updatesList.push(
                            <div key={key}>
                              Change <strong>{cleanKey}</strong> from <span style={{ textDecoration: 'line-through', color: '#64748b' }}>{oldValStr}</span> to <strong>{newValStr}</strong>
                            </div>
                          );
                        });
                      }

                      description = (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', fontSize: '0.85em', marginTop: '4px' }}>
                          {updatesList.length > 0 ? updatesList : 'No modifications detected.'}
                        </div>
                      );
                    }

                    return (
                      <div key={h.id} style={{
                        position: 'relative',
                        padding: '12px',
                        background: bg,
                        border: `1px solid ${border}`,
                        borderRadius: '8px',
                        boxShadow: '0 1px 2px rgba(0,0,0,0.02)'
                      }}>
                        <div style={{
                          position: 'absolute',
                          left: '-26px',
                          top: '14px',
                          width: '10px',
                          height: '10px',
                          borderRadius: '50%',
                          background: color,
                          border: '2px solid #fff'
                        }} />

                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                          <span style={{ fontWeight: '700', color: color, fontSize: '0.9em' }}>
                            {icon && `${icon} `}{title}
                          </span>
                          <span style={{ fontSize: '0.75em', color: '#64748b' }}>
                            {new Date(h.created_at).toLocaleString()}
                          </span>
                        </div>

                        <div style={{ fontSize: '0.75em', color: '#64748b', marginBottom: '6px' }}>
                          Performed by: <strong>{h.staff?.full_name ? h.staff.full_name : (h.staff_id ? (staffList.find(s => String(s.id) === String(h.staff_id))?.full_name || `Staff #${h.staff_id}`) : (t.source === 'TELEGRAM' ? 'Telegram Bot' : 'Web Dashboard'))}</strong>
                        </div>

                        {description}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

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
                      <strong style={{ fontSize: '0.85em', color: '#4a90e2' }}>{c.staff?.full_name ? c.staff.full_name : (c.staff_id ? (staffList.find(s => String(s.id) === String(c.staff_id))?.full_name || `Staff #${c.staff_id}`) : 'Unknown')}:</strong>
                      <span style={{ fontSize: '0.9em', marginLeft: '5px' }}>{c.body}</span>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2px' }}>
                        <div style={{ fontSize: '0.75em', color: '#999' }}>{new Date(c.created_at).toLocaleString()}</div>
                        <div style={{ display: 'flex', gap: '5px' }}>
                          {c.staff_id === currentUserId && (
                            <>
                              <button onClick={() => { setEditingCommentId(c.id); setEditingCommentBody(c.body); }} className="btn-mini" style={{ padding: '2px 5px', fontSize: '0.75rem', background: 'transparent', color: '#4a90e2', border: '1px solid #4a90e2' }}>Edit</button>
                              <button onClick={() => handleDeleteComment(t.id, c.id)} className="btn-mini" style={{ padding: '2px 5px', fontSize: '0.75rem', background: 'transparent', color: '#d9534f', border: '1px solid #d9534f' }}>Delete</button>
                            </>
                          )}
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

  const modalOverlayStyle = {
    position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
    backgroundColor: 'rgba(0,0,0,0.5)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 1000
  };
  const modalContentStyle = {
    background: 'white', padding: '30px', borderRadius: '10px', width: '600px', maxHeight: '90vh', overflowY: 'auto',
    display: 'flex', flexDirection: 'column', gap: '20px', color: '#333', boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)'
  };
  const inputStyle = { padding: '10px', borderRadius: '6px', border: '1px solid #cbd5e1', width: '100%', boxSizing: 'border-box', fontSize: '14px' };
  const labelStyle = { display: 'block', marginBottom: '5px', fontWeight: '600', color: '#475569', fontSize: '14px' };

  return (
    <div className="container">
      <header className="app-header">
        <div>
          <h1>Last Call</h1>
          <p className="subtitle">Role: <strong>{role}</strong></p>
        </div>
        <div className="role-switcher" style={{ display: 'flex', gap: '20px', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.9rem', color: '#64748b', background: '#f8fafc', padding: '4px 12px', borderRadius: '20px', border: '1px solid #e2e8f0', whiteSpace: 'nowrap' }}>
            <span>Logged in as:</span>
            <select value={currentUserId} onChange={(e) => setCurrentUserId(parseInt(e.target.value))} style={{ padding: '4px 8px', borderRadius: '4px', border: 'none', background: 'transparent', cursor: 'pointer', color: '#475569', fontWeight: '400', outline: 'none' }}>
              {staffList.filter(s => s.role === role.toUpperCase()).map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}
            </select>
          </div>
          <button className={role.toUpperCase() === 'OPERATOR' ? 'active' : ''} onClick={() => { setRole('OPERATOR'); const ops = staffList.filter(s => s.role === 'OPERATOR'); if (ops.length > 0) setCurrentUserId(ops[0].id); }}>Operator</button>
          <button className={role.toUpperCase() === 'MANAGER' ? 'active' : ''} onClick={() => { setRole('MANAGER'); const mgrs = staffList.filter(s => s.role === 'MANAGER'); if (mgrs.length > 0) setCurrentUserId(mgrs[0].id); }}>Manager</button>
        </div>
      </header>

      {role.toUpperCase() === 'MANAGER' && analytics && (
        <section className="manager-dashboard-v2">
          <div className="analytics-grid">
            <div className="stat-card highlights" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
              <div className="mini-stat" style={{ borderBottom: '1px solid #eee', paddingBottom: '15px', marginBottom: '15px' }}>
                <label style={{ fontSize: '1.2em', color: '#64748b' }}>Total Active</label>
                <p style={{ fontSize: '2.5em', margin: '5px 0', fontWeight: 'bold' }}>{tickets.length}</p>
              </div>
              <div className="mini-stat">
                <label style={{ fontSize: '1.2em', color: '#64748b' }}>Urgent</label>
                <p className="text-red" style={{ fontSize: '2.5em', margin: '5px 0', fontWeight: 'bold', color: '#ef4444' }}>{tickets.filter(t => t.priority?.code === 'URGENT').length}</p>
              </div>
            </div>

            <div className="stat-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
                <h3 style={{ margin: 0, color: '#334155' }}>Problem Categories</h3>
                <div className="chart-toggle">
                  <button className={categoryView === 'overall' ? 'active-mini' : 'btn-mini'} onClick={() => setCategoryView('overall')} style={{ padding: '4px 8px', borderRadius: '4px', border: '1px solid #cbd5e1', background: categoryView === 'overall' ? '#e2e8f0' : '#fff', cursor: 'pointer', marginRight: '5px' }}>Overall</button>
                  <button className={categoryView === 'monthly' ? 'active-mini' : 'btn-mini'} onClick={() => setCategoryView('monthly')} style={{ padding: '4px 8px', borderRadius: '4px', border: '1px solid #cbd5e1', background: categoryView === 'monthly' ? '#e2e8f0' : '#fff', cursor: 'pointer' }}>This Month</button>
                </div>
              </div>
              {analytics && (
                <Bar
                  data={{
                    labels: categoryView === 'overall' ? Object.keys(analytics.categories || {}) : Object.keys(analytics.categories_monthly || {}),
                    datasets: [{
                      label: categoryView === 'overall' ? 'Total Tickets' : 'Tickets (Current Month)',
                      data: categoryView === 'overall' ? Object.values(analytics.categories || {}) : Object.values(analytics.categories_monthly || {}),
                      backgroundColor: categoryView === 'overall' ? '#3b82f6' : '#f59e0b',
                      borderRadius: 4
                    }]
                  }}
                  options={{ responsive: true, scales: { y: { beginAtZero: true } } }}
                />
              )}
            </div>

            <div className="stat-card">
              <h3 style={{ margin: '0 0 15px 0', color: '#334155' }}>Problems Solved Each Month</h3>
              {analytics.monthly_solved && (
                <Bar
                  data={{
                    labels: Object.keys(analytics.monthly_solved).sort(),
                    datasets: [{
                      label: 'Solved',
                      data: Object.values(analytics.monthly_solved),
                      backgroundColor: '#10b981',
                      borderRadius: 4
                    }]
                  }}
                  options={{ responsive: true, scales: { y: { beginAtZero: true } } }}
                />
              )}
            </div>
          </div>

          <div className="card" style={{ marginTop: '30px', padding: '25px', background: '#fff', borderRadius: '10px', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }}>
            <h2 style={{ margin: '0 0 20px 0', color: '#1e293b' }}>SOP Documents Manager</h2>

            <form onSubmit={handleDocUpload} style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap', marginBottom: '25px', paddingBottom: '20px', borderBottom: '1px solid #e2e8f0' }}>
              <div style={{ flex: '1', minWidth: '200px' }}>
                <label style={labelStyle}>SOP Document (PDF):</label>
                <input
                  id="document-file-input"
                  type="file"
                  accept=".pdf"
                  required
                  multiple
                  onChange={(e) => setUploadFiles(Array.from(e.target.files))}
                  style={inputStyle}
                />
              </div>
              <div style={{ width: '200px' }}>
                <label style={labelStyle}>Category:</label>
                <select
                  value={docCategoryInput}
                  onChange={(e) => setDocCategoryInput(e.target.value)}
                  style={inputStyle}
                >
                  <option value="">-- No Category --</option>
                  {documentCategories.map(c => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              <button
                type="submit"
                disabled={isUploadingDoc}
                className="btn-status"
                style={{ background: '#10b981', color: 'white', padding: '10px 20px', border: 'none', fontWeight: 'bold' }}
              >
                {isUploadingDoc ? 'Uploading...' : 'Upload'}
              </button>
            </form>

            <div style={{ maxHeight: '350px', overflowY: 'auto', border: '1px solid #e2e8f0', borderRadius: '8px', background: '#f8fafc', padding: '15px' }}>
              {sopDocuments.length === 0 ? (
                <p style={{ textAlign: 'center', color: '#64748b', margin: 0, padding: '20px 0' }}>No SOP documents uploaded yet.</p>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '15px' }}>
                  {sopDocuments.map(doc => {
                    const catName = documentCategories.find(c => c.id === doc.document_category_id)?.name || 'None';
                    const apiUrl = import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.hostname}:8000`;
                    const docUrl = `${apiUrl}/admin/documents/${doc.id}/download`;
                    return (
                      <div key={doc.id} className="ticket-item" style={{ padding: '15px', border: '1px solid #e2e8f0', margin: 0, borderRadius: '8px', background: '#fff', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', height: '140px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)', boxSizing: 'border-box' }}>
                        <div>
                          <div style={{ fontWeight: 'bold', fontSize: '0.9em', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            <a href={docUrl} target="_blank" rel="noreferrer" style={{ textDecoration: 'none', color: '#3b82f6' }} title={doc.file_name}>
                              {doc.file_name}
                            </a>
                          </div>
                          <div style={{ fontSize: '0.8em', color: '#64748b', marginTop: '6px' }}>
                            <strong>Category:</strong> {catName}
                          </div>
                          <div style={{ fontSize: '0.75em', color: '#94a3b8', marginTop: '2px' }}>
                            {new Date(doc.created_at).toLocaleDateString()}
                          </div>
                        </div>
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '10px' }}>
                          <a
                            href={docUrl}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-status"
                            style={{ textDecoration: 'none', display: 'inline-block', background: '#3b82f6', color: 'white', border: 'none', padding: '4px 8px', fontSize: '0.8em', borderRadius: '4px' }}
                          >
                            View
                          </a>
                          <button
                            onClick={() => handleDocDelete(doc.id)}
                            className="btn-delete"
                            style={{ padding: '4px 8px', fontSize: '0.8em' }}
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

        </section>
      )}

      <section className="list-section">
        <div className="list-header-row">
          <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <h2>Ticket Queue</h2>
            <button onClick={() => setIsCreateModalOpen(true)} className="btn-status" style={{ background: '#10b981', color: 'white', border: 'none' }}>+ New Ticket</button>
          </div>
          <input type="text" placeholder="Search Title, Driver, or License Plate..." className="search-input" onChange={(e) => setSearchTerm(e.target.value)} />
        </div>

        <div className="filters-row" style={{ display: 'flex', alignItems: 'flex-end', gap: '15px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
            <label style={{ fontSize: '0.85em', color: '#64748b' }}>Priority:</label>
            <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
              <option value="">All Priorities</option>
              {priorities.map(p => <option key={p.id} value={p.code}>{p.label}</option>)}
            </select>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
            <label style={{ fontSize: '0.85em', color: '#64748b' }}>Status:</label>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              {statuses.map(s => <option key={s.id} value={s.name}>{s.name}</option>)}
            </select>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}><label style={{ fontSize: '0.85em', color: '#64748b' }}>From Date:</label><input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} /></div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}><label style={{ fontSize: '0.85em', color: '#64748b' }}>To Date:</label><input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} /></div>
          <label style={{ display: 'flex', alignItems: 'center', gap: '5px', whiteSpace: 'nowrap', paddingBottom: '8px' }}>
            <input type="checkbox" checked={unassignedFilter} onChange={(e) => setUnassignedFilter(e.target.checked)} />
            Unassigned Only
          </label>
          <div style={{ paddingBottom: '2px' }}>
            <button onClick={() => { setPriorityFilter(''); setStatusFilter(''); setDateFrom(''); setDateTo(''); setSearchTerm(''); setUnassignedFilter(false); }}>Clear Filters</button>
          </div>
        </div>

        {role.toUpperCase() === 'OPERATOR' && (myTickets.length > 0 || myCompletedTickets.length > 0) && (
          <div className="my-activity-zone" style={{ marginBottom: '20px' }}>
            <h3 className="zone-label" style={{ color: '#8b5cf6' }}>My Activity</h3>
            {myTickets.length > 0 && <div className="ticket-list">{myTickets.map(renderTicketCard)}</div>}

            {myCompletedTickets.length > 0 && (
              <div style={{ marginTop: myTickets.length > 0 ? '20px' : '0' }}>
                <h4 style={{ color: '#8b5cf6', marginBottom: '10px' }}>My Resolved Tasks</h4>
                <div className="ticket-list" style={{ opacity: 0.7 }}>{myCompletedTickets.map(renderTicketCard)}</div>
              </div>
            )}
          </div>
        )}

        {urgentTickets.length > 0 && (
          <div className="urgent-zone">
            <h3 className="zone-label">⚠️ Priority</h3>
            <div className="ticket-list">{urgentTickets.map(renderTicketCard)}</div>
          </div>
        )}

        <div className="standard-zone">
          <h3 className="zone-label">General Activity</h3>
          <div className="ticket-list">
            {regularTickets.slice((currentPage - 1) * TICKETS_PER_PAGE, currentPage * TICKETS_PER_PAGE).map(renderTicketCard)}
          </div>
        </div>

        {generalCompletedTickets.length > 0 && (
          <div className="completed-zone" style={{ opacity: 0.7, marginTop: '30px' }}>
            <h3 className="zone-label">✅ Solved / Closed Activity</h3>
            <div className="ticket-list">
              {generalCompletedTickets.slice((currentPage - 1) * TICKETS_PER_PAGE, currentPage * TICKETS_PER_PAGE).map(renderTicketCard)}
            </div>
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'center', gap: '15px', marginTop: '30px', marginBottom: '20px' }}>
          <button
            disabled={currentPage === 1}
            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
            style={{ padding: '8px 16px', background: currentPage === 1 ? '#e2e8f0' : '#3b82f6', color: currentPage === 1 ? '#94a3b8' : 'white', border: 'none', borderRadius: '4px', cursor: currentPage === 1 ? 'not-allowed' : 'pointer' }}
          >
            Previous
          </button>
          <span style={{ display: 'flex', alignItems: 'center', fontWeight: 'bold' }}>Page {currentPage}</span>
          <button
            disabled={currentPage * TICKETS_PER_PAGE >= Math.max(regularTickets.length, generalCompletedTickets.length)}
            onClick={() => setCurrentPage(p => p + 1)}
            style={{ padding: '8px 16px', background: currentPage * TICKETS_PER_PAGE >= Math.max(regularTickets.length, generalCompletedTickets.length) ? '#e2e8f0' : '#3b82f6', color: currentPage * TICKETS_PER_PAGE >= Math.max(regularTickets.length, generalCompletedTickets.length) ? '#94a3b8' : 'white', border: 'none', borderRadius: '4px', cursor: currentPage * TICKETS_PER_PAGE >= Math.max(regularTickets.length, generalCompletedTickets.length) ? 'not-allowed' : 'pointer' }}
          >
            Next Page
          </button>
        </div>
      </section>

      {/* CREATE MODAL */}
      {isCreateModalOpen && (
        <div style={modalOverlayStyle}>
          <div style={modalContentStyle}>
            <h2 style={{ margin: '0 0 5px 0', borderBottom: '2px solid #f1f5f9', paddingBottom: '15px' }}>Create New Ticket</h2>
            <form onSubmit={handleCreateSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '15px' }}>
                <div>
                  <label style={labelStyle}>Vehicle:</label>
                  <select required style={inputStyle} value={createFormData.vehicle_id} onChange={(e) => setCreateFormData({ ...createFormData, vehicle_id: e.target.value })}>
                    <option value="">-- Select Vehicle --</option>
                    {vehicles.map(v => <option key={v.id} value={v.id}>{v.license_plate} ({v.make_model})</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Driver:</label>
                  <select required style={inputStyle} value={createFormData.driver_id} onChange={(e) => setCreateFormData({ ...createFormData, driver_id: e.target.value })}>
                    <option value="">-- Select Driver --</option>
                    {drivers.map(d => <option key={d.id} value={d.id}>{d.full_name} ({d.phone_number})</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Category:</label>
                  <select required style={inputStyle} value={createFormData.ticket_category_id} onChange={(e) => setCreateFormData({ ...createFormData, ticket_category_id: e.target.value })}>
                    <option value="">-- Select Category --</option>
                    {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Priority:</label>
                  <select required style={inputStyle} value={createFormData.priority_level_id} onChange={(e) => setCreateFormData({ ...createFormData, priority_level_id: e.target.value })}>
                    <option value="">-- Select Priority --</option>
                    {priorities.map(p => <option key={p.id} value={p.id}>{p.label}</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Language:</label>
                  <select required style={inputStyle} value={createFormData.original_message_lang_id} onChange={(e) => setCreateFormData({ ...createFormData, original_message_lang_id: e.target.value })}>
                    <option value="">-- Select Language --</option>
                    {languages.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}
                  </select>
                </div>
              </div>
              <div><label style={labelStyle}>Title:</label><input type="text" required style={inputStyle} value={createFormData.title} onChange={(e) => setCreateFormData({ ...createFormData, title: e.target.value })} /></div>
              <div><label style={labelStyle}>Description:</label><textarea required style={{ ...inputStyle, height: '100px', resize: 'vertical' }} value={createFormData.description} onChange={(e) => setCreateFormData({ ...createFormData, description: e.target.value })} /></div>

              <div style={{ background: '#f0fdf4', padding: '15px', borderRadius: '6px', border: '1px solid #bbf7d0', marginTop: '5px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                  <label style={{ ...labelStyle, margin: 0, color: '#166534' }}>AI Overview:</label>
                  <button type="button" onClick={handleGenerateAI} disabled={isGeneratingAI} style={{ padding: '6px 12px', background: isGeneratingAI ? '#cbd5e1' : '#10b981', color: 'white', border: 'none', borderRadius: '4px', cursor: isGeneratingAI ? 'not-allowed' : 'pointer', fontSize: '0.85em', fontWeight: 'bold' }}>
                    {isGeneratingAI ? 'Generating...' : 'Generate with AI'}
                  </button>
                </div>
                <textarea style={{ ...inputStyle, height: '80px', resize: 'vertical', background: '#fff', borderColor: '#bbf7d0' }} value={createFormData.ai_suggestion} onChange={(e) => setCreateFormData({ ...createFormData, ai_suggestion: e.target.value })} placeholder="Click Generate to auto-fill SOP instructions, or type manually..." />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '15px', paddingTop: '15px', borderTop: '1px solid #f1f5f9' }}>
                <button type="button" onClick={() => setIsCreateModalOpen(false)} style={{ padding: '10px 15px', cursor: 'pointer', border: '1px solid #cbd5e1', background: '#f8fafc', borderRadius: '6px', fontWeight: '500' }}>Cancel</button>
                <button type="submit" style={{ padding: '10px 15px', background: '#10b981', color: 'white', border: 'none', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}>Create</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* COMPREHENSIVE EDIT MODAL */}
      {isEditModalOpen && (
        <div style={modalOverlayStyle}>
          <div style={modalContentStyle}>
            <h2 style={{ margin: '0 0 5px 0', color: '#1e293b', borderBottom: '2px solid #f1f5f9', paddingBottom: '15px' }}>Modify Report Data</h2>
            <form onSubmit={handleEditSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '15px' }}>
                <div>
                  <label style={labelStyle}>Category:</label>
                  <select style={inputStyle} value={editFormData.ticket_category_id} onChange={(e) => setEditFormData({ ...editFormData, ticket_category_id: e.target.value })}>
                    <option value="">-- Keep Current --</option>
                    {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Priority:</label>
                  <select style={inputStyle} value={editFormData.priority_level_id} onChange={(e) => setEditFormData({ ...editFormData, priority_level_id: e.target.value })}>
                    <option value="">-- Keep Current --</option>
                    {priorities.map(p => <option key={p.id} value={p.id}>{p.label}</option>)}
                  </select>
                </div>

                <div>
                  <label style={labelStyle}>Operator:</label>
                  <select style={inputStyle} value={editFormData.operator_id} onChange={(e) => setEditFormData({ ...editFormData, operator_id: e.target.value })}>
                    <option value="">-- Unassigned --</option>
                    {staffList.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}
                  </select>
                </div>
                <div>
                  <label style={labelStyle}>Status:</label>
                  <select style={inputStyle} value={editFormData.status_id} onChange={(e) => setEditFormData({ ...editFormData, status_id: e.target.value })}>
                    <option value="">-- Keep Current --</option>
                    {statuses.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                </div>
              </div>

              <div><label style={labelStyle}>Title:</label><input type="text" style={inputStyle} value={editFormData.title} onChange={(e) => setEditFormData({ ...editFormData, title: e.target.value })} placeholder="Keep Current" /></div>
              <div><label style={labelStyle}>Description:</label><textarea style={{ ...inputStyle, height: '100px', resize: 'vertical' }} value={editFormData.description} onChange={(e) => setEditFormData({ ...editFormData, description: e.target.value })} placeholder="Keep Current" /></div>

              {editFormData.ai_suggestion !== undefined && editFormData.ai_suggestion !== null && editFormData.ai_suggestion !== '' && (
                <div><label style={labelStyle}>AI Overview:</label><textarea style={{ ...inputStyle, height: '80px', resize: 'vertical', background: '#f8fafc' }} value={editFormData.ai_suggestion} onChange={(e) => setEditFormData({ ...editFormData, ai_suggestion: e.target.value })} /></div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '15px', paddingTop: '15px', borderTop: '1px solid #f1f5f9' }}>
                <button type="button" onClick={() => setIsEditModalOpen(false)} style={{ padding: '10px 15px', cursor: 'pointer', border: '1px solid #cbd5e1', background: '#f8fafc', borderRadius: '6px', fontWeight: '500' }}>Cancel</button>
                <button type="submit" style={{ padding: '10px 15px', background: '#3b82f6', color: 'white', border: 'none', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}>Update Data</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* RESOLVE MODAL */}
      {isResolveModalOpen && (
        <div style={modalOverlayStyle}>
          <div style={{ ...modalContentStyle, width: '500px' }}>
            <h2 style={{ margin: '0 0 5px 0', borderBottom: '2px solid #f1f5f9', paddingBottom: '15px' }}>Mark as Resolved</h2>
            <form onSubmit={handleResolveSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              <div>
                <label style={labelStyle}>Resolution Type:</label>
                <select required style={inputStyle} value={resolveFormData.resolution_type_id} onChange={(e) => setResolveFormData({ ...resolveFormData, resolution_type_id: e.target.value })}>
                  <option value="">-- Select Resolution --</option>
                  {resolutionTypes.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
                </select>
              </div>
              <div><label style={labelStyle}>Resolution Notes:</label><textarea required style={{ ...inputStyle, height: '100px', resize: 'vertical' }} value={resolveFormData.resolution_notes} onChange={(e) => setResolveFormData({ ...resolveFormData, resolution_notes: e.target.value })} /></div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '15px', paddingTop: '15px', borderTop: '1px solid #f1f5f9' }}>
                <button type="button" onClick={() => setIsResolveModalOpen(false)} style={{ padding: '10px 15px', cursor: 'pointer', border: '1px solid #cbd5e1', background: '#f8fafc', borderRadius: '6px', fontWeight: '500' }}>Cancel</button>
                <button type="submit" style={{ padding: '10px 15px', background: '#10b981', color: 'white', border: 'none', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}>Resolve</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;