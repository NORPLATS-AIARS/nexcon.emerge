import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';
import { 
  Terminal, 
  PaperPlaneTilt, 
  Clock, 
  CheckCircle, 
  XCircle, 
  CircleNotch,
  Brain,
  Gear,
  Eye,
  Database,
  List,
  SignOut,
  Play
} from '@phosphor-icons/react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const WS_URL = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');

const STATUS_COLORS = {
  PENDING: { text: 'text-[#FFEA00]', bg: 'bg-[#FFEA00]', glow: 'glow-yellow' },
  PLANNING: { text: 'text-[#FFEA00]', bg: 'bg-[#FFEA00]', glow: 'glow-yellow' },
  EXECUTING: { text: 'text-[#00E5FF]', bg: 'bg-[#00E5FF]', glow: 'glow-cyan' },
  REVIEWING: { text: 'text-[#FF007F]', bg: 'bg-[#FF007F]', glow: 'glow-pink' },
  COMPLETED: { text: 'text-[#39FF14]', bg: 'bg-[#39FF14]', glow: 'glow-green' },
  FAILED: { text: 'text-[#FF3B30]', bg: 'bg-[#FF3B30]', glow: '' }
};

const AGENT_ICONS = {
  planner: Brain,
  executor: Gear,
  critic: Eye,
  memory: Database
};

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [taskInput, setTaskInput] = useState('');
  const [tasks, setTasks] = useState([]);
  const [selectedTask, setSelectedTask] = useState(null);
  const [agentStatus, setAgentStatus] = useState({ planner: 'idle', executor: 'idle', critic: 'idle', memory: 'idle' });
  const [logs, setLogs] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const logsEndRef = useRef(null);
  const wsRef = useRef(null);

  useEffect(() => {
    fetchTasks();
    fetchAgentStatus();
  }, []);

  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  useEffect(() => {
    if (selectedTask && WS_URL) {
      connectWebSocket(selectedTask.id);
    }
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [selectedTask?.id]);

  const connectWebSocket = (taskId) => {
    if (wsRef.current) {
      wsRef.current.close();
    }
    
    const ws = new WebSocket(`${WS_URL}/ws/tasks/${taskId}`);
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWsMessage(data);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    wsRef.current = ws;
  };

  const handleWsMessage = (data) => {
    switch (data.type) {
      case 'status':
        setSelectedTask(prev => prev ? { ...prev, status: data.status } : null);
        setTasks(prev => prev.map(t => t.id === selectedTask?.id ? { ...t, status: data.status } : t));
        break;
      case 'agent_status':
        setAgentStatus(prev => ({ ...prev, [data.agent]: data.status }));
        break;
      case 'log':
        setLogs(prev => [...prev, { message: data.message, timestamp: new Date().toISOString() }]);
        break;
      case 'step_created':
        setSelectedTask(prev => prev ? { ...prev, steps: [...(prev.steps || []), data.step] } : null);
        break;
      case 'step_status':
        setSelectedTask(prev => {
          if (!prev) return null;
          const steps = prev.steps.map(s => s.id === data.step_id ? { ...s, status: data.status, output: data.output || s.output } : s);
          return { ...prev, steps };
        });
        break;
      case 'result':
        setSelectedTask(prev => prev ? { ...prev, result: data.result, review: data.review } : null);
        break;
      default:
        break;
    }
  };

  const fetchTasks = async () => {
    try {
      const { data } = await axios.get(`${API}/tasks`, { withCredentials: true });
      setTasks(data);
    } catch (error) {
      console.error('Failed to fetch tasks:', error);
    }
  };

  const fetchAgentStatus = async () => {
    try {
      const { data } = await axios.get(`${API}/agents/status`, { withCredentials: true });
      setAgentStatus(data);
    } catch (error) {
      console.error('Failed to fetch agent status:', error);
    }
  };

  const fetchTaskDetails = async (taskId) => {
    try {
      const { data } = await axios.get(`${API}/tasks/${taskId}`, { withCredentials: true });
      setSelectedTask(data);
      setLogs([]);
    } catch (error) {
      console.error('Failed to fetch task:', error);
    }
  };

  const handleSubmitTask = async (e) => {
    e.preventDefault();
    if (!taskInput.trim() || submitting) return;
    
    setSubmitting(true);
    setLogs([]);
    
    try {
      const { data } = await axios.post(`${API}/tasks`, { input: taskInput }, { withCredentials: true });
      setTasks(prev => [data, ...prev]);
      setSelectedTask(data);
      setTaskInput('');
      
      // Start polling for updates
      pollTaskStatus(data.id);
    } catch (error) {
      console.error('Failed to create task:', error);
    } finally {
      setSubmitting(false);
    }
  };

  const pollTaskStatus = async (taskId) => {
    const poll = async () => {
      try {
        const { data } = await axios.get(`${API}/tasks/${taskId}`, { withCredentials: true });
        setSelectedTask(data);
        setTasks(prev => prev.map(t => t.id === taskId ? data : t));
        
        // Continue polling if not completed or failed
        if (data.status !== 'COMPLETED' && data.status !== 'FAILED') {
          setTimeout(poll, 2000);
        }
      } catch (error) {
        console.error('Poll error:', error);
      }
    };
    
    // Start polling after a short delay
    setTimeout(poll, 1000);
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'PENDING':
      case 'PLANNING':
        return <Clock size={16} className="text-[#FFEA00]" />;
      case 'EXECUTING':
        return <CircleNotch size={16} className="text-[#00E5FF] animate-spin" />;
      case 'REVIEWING':
        return <Eye size={16} className="text-[#FF007F]" />;
      case 'COMPLETED':
        return <CheckCircle size={16} className="text-[#39FF14]" />;
      case 'FAILED':
        return <XCircle size={16} className="text-[#FF3B30]" />;
      default:
        return <CircleNotch size={16} />;
    }
  };

  return (
    <div className="min-h-screen bg-[#050510]" data-testid="dashboard">
      {/* Header */}
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-[#050510]/80 border-b border-[#1A1A2E]">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <Terminal size={28} weight="thin" className="text-[#00E5FF]" />
            <h1 className="font-heading text-xl tracking-tight text-white">nexcon<span className="text-[#00E5FF]">.</span>emerge</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-[#8B9BB4] text-sm font-mono">{user?.email}</span>
            <button 
              onClick={handleLogout}
              className="text-[#8B9BB4] hover:text-[#00E5FF] transition-colors"
              data-testid="logout-button"
            >
              <SignOut size={20} />
            </button>
          </div>
        </div>
      </header>

      {/* Main Grid */}
      <main className="grid grid-cols-1 md:grid-cols-12 gap-4 md:gap-6 p-4 md:p-6 lg:p-8">
        
        {/* Left Panel - Chat Input & Task List */}
        <div className="col-span-12 md:col-span-4 lg:col-span-3 space-y-4">
          {/* Task Input */}
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4" data-testid="task-input-panel">
            <h2 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em] mb-4">New Task</h2>
            <form onSubmit={handleSubmitTask}>
              <textarea
                value={taskInput}
                onChange={(e) => setTaskInput(e.target.value)}
                placeholder="Describe your task..."
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] focus:ring-1 focus:ring-[#00E5FF] text-white font-mono text-sm placeholder:text-[#4B5A73] p-4 outline-none transition-colors resize-none h-32"
                data-testid="task-input"
              />
              <button
                type="submit"
                disabled={submitting || !taskInput.trim()}
                className="w-full mt-3 bg-transparent border border-[#00E5FF] text-[#00E5FF] hover:bg-[#00E5FF]/10 hover:shadow-[0_0_15px_rgba(0,229,255,0.4)] transition-all duration-300 p-3 font-mono text-sm uppercase tracking-[0.15em] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                data-testid="submit-task-button"
              >
                {submitting ? (
                  <>
                    <CircleNotch size={16} className="animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <PaperPlaneTilt size={16} />
                    Execute
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Task History */}
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4" data-testid="task-history-panel">
            <div className="flex items-center gap-2 mb-4">
              <List size={16} className="text-[#00E5FF]" />
              <h2 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em]">Task History</h2>
            </div>
            <div className="space-y-2 max-h-[400px] overflow-y-auto">
              {tasks.length === 0 ? (
                <p className="text-[#4B5A73] text-sm font-mono text-center py-8">No tasks yet</p>
              ) : (
                tasks.map((task) => (
                  <button
                    key={task.id}
                    onClick={() => fetchTaskDetails(task.id)}
                    className={`w-full text-left p-3 border transition-all duration-200 ${
                      selectedTask?.id === task.id 
                        ? 'bg-[#1C1C30] border-[#00E5FF]' 
                        : 'bg-[#050510] border-[#1A1A2E] hover:border-[#4B5A73]'
                    }`}
                    data-testid={`task-item-${task.id}`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      {getStatusIcon(task.status)}
                      <span className={`text-xs font-mono uppercase ${STATUS_COLORS[task.status]?.text || 'text-[#8B9BB4]'}`}>
                        {task.status}
                      </span>
                    </div>
                    <p className="text-white text-sm truncate">{task.input}</p>
                    <p className="text-[#4B5A73] text-xs font-mono mt-1">
                      {new Date(task.created_at).toLocaleString()}
                    </p>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Center Panel - Timeline & Steps */}
        <div className="col-span-12 md:col-span-8 lg:col-span-6 space-y-4">
          {selectedTask ? (
            <>
              {/* Task Header */}
              <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4" data-testid="task-detail-panel">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <div className="flex items-center gap-2 mb-2">
                      {getStatusIcon(selectedTask.status)}
                      <span className={`text-sm font-mono uppercase ${STATUS_COLORS[selectedTask.status]?.text || 'text-[#8B9BB4]'}`}>
                        {selectedTask.status}
                      </span>
                    </div>
                    <p className="text-white text-lg">{selectedTask.input}</p>
                  </div>
                </div>

                {/* Timeline */}
                <div className="mt-6" data-testid="task-timeline">
                  <h3 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em] mb-4">Execution Timeline</h3>
                  <div className="relative">
                    {selectedTask.steps && selectedTask.steps.length > 0 ? (
                      <div className="space-y-4">
                        {selectedTask.steps.map((step, index) => (
                          <div key={step.id} className="flex gap-4 animate-fade-in-up" style={{ animationDelay: `${index * 100}ms` }} data-testid={`step-${step.id}`}>
                            {/* Timeline line */}
                            <div className="flex flex-col items-center">
                              <div className={`w-3 h-3 border ${
                                step.status === 'completed' ? 'border-[#39FF14] bg-[#39FF14]' :
                                step.status === 'running' ? 'border-[#00E5FF] bg-[#00E5FF] animate-pulse' :
                                'border-[#4B5A73]'
                              }`} />
                              {index < selectedTask.steps.length - 1 && (
                                <div className="w-px h-full min-h-[40px] bg-[#1A1A2E]" />
                              )}
                            </div>
                            {/* Step content */}
                            <div className="flex-1 pb-4">
                              <div className="flex items-center gap-2 mb-1">
                                <span className="text-white text-sm font-medium capitalize">{step.action}</span>
                                <span className="text-[#4B5A73] text-xs font-mono">via {step.tool}</span>
                              </div>
                              {step.description && (
                                <p className="text-[#8B9BB4] text-sm">{step.description}</p>
                              )}
                              {step.output && (
                                <div className="mt-2 bg-[#050510] border border-[#1A1A2E] p-3 max-h-40 overflow-y-auto">
                                  <pre className="text-[#39FF14] text-xs font-mono whitespace-pre-wrap">{step.output}</pre>
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-[#4B5A73] text-sm font-mono text-center py-4">Waiting for steps...</p>
                    )}
                  </div>
                </div>

                {/* Result */}
                {selectedTask.result && (
                  <div className="mt-6" data-testid="task-result">
                    <h3 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em] mb-4">Final Output</h3>
                    <div className="bg-[#000000] border border-[#1A1A2E] p-4 max-h-60 overflow-y-auto">
                      <pre className="text-[#39FF14] text-xs font-mono whitespace-pre-wrap leading-relaxed">{selectedTask.result}</pre>
                    </div>
                    {selectedTask.review && (
                      <div className="mt-3 flex items-center gap-4">
                        <span className="text-[#8B9BB4] text-xs font-mono">Score: </span>
                        <span className={`text-sm font-mono ${selectedTask.review.score >= 7 ? 'text-[#39FF14]' : 'text-[#FF3B30]'}`}>
                          {selectedTask.review.score}/10
                        </span>
                        {selectedTask.review.feedback && (
                          <span className="text-[#4B5A73] text-xs">{selectedTask.review.feedback}</span>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-8 flex flex-col items-center justify-center min-h-[400px]">
              <Play size={48} className="text-[#1A1A2E] mb-4" />
              <p className="text-[#4B5A73] text-sm font-mono">Select a task or create a new one</p>
            </div>
          )}
        </div>

        {/* Right Panel - Agent Status & Logs */}
        <div className="col-span-12 lg:col-span-3 space-y-4">
          {/* Agent Status */}
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4" data-testid="agent-status-panel">
            <h2 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em] mb-4">Agent Status</h2>
            <div className="space-y-3">
              {Object.entries(agentStatus).map(([agent, status]) => {
                const Icon = AGENT_ICONS[agent];
                return (
                  <div 
                    key={agent} 
                    className={`flex items-center justify-between p-3 bg-[#050510] border transition-all duration-300 ${
                      status === 'active' ? 'border-[#00E5FF] glow-cyan' : 'border-[#1A1A2E]'
                    }`}
                    data-testid={`agent-${agent}`}
                  >
                    <div className="flex items-center gap-2">
                      <Icon size={18} className={status === 'active' ? 'text-[#00E5FF]' : 'text-[#4B5A73]'} />
                      <span className="text-white text-sm capitalize">{agent}</span>
                    </div>
                    <span className={`text-xs font-mono uppercase ${status === 'active' ? 'text-[#00E5FF]' : 'text-[#4B5A73]'}`}>
                      {status}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Logs */}
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4" data-testid="logs-panel">
            <h2 className="font-mono text-xs text-[#8B9BB4] uppercase tracking-[0.2em] mb-4">Execution Logs</h2>
            <div className="bg-[#000000] border border-[#1A1A2E] p-4 h-[300px] overflow-y-auto font-mono text-xs">
              {logs.length === 0 ? (
                <p className="text-[#4B5A73]">Waiting for logs...</p>
              ) : (
                logs.map((log, index) => (
                  <div key={index} className="text-[#39FF14] leading-relaxed animate-fade-in-up" data-testid={`log-${index}`}>
                    <span className="text-[#4B5A73]">[{new Date(log.timestamp).toLocaleTimeString()}]</span> {log.message}
                  </div>
                ))
              )}
              <div ref={logsEndRef} />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
