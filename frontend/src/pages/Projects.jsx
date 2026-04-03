import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';
import { 
  Terminal, 
  Plus, 
  Folder,
  Trash,
  Clock,
  SignOut,
  CircleNotch,
  Robot,
  ChartLine,
  CreditCard,
  GithubLogo,
  Gear,
  MagnifyingGlass,
  GridFour,
  List
} from '@phosphor-icons/react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Projects() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState('blank');
  const [showNewProject, setShowNewProject] = useState(false);
  const [showAgents, setShowAgents] = useState(false);
  const [showAnalytics, setShowAnalytics] = useState(false);
  const [showCredits, setShowCredits] = useState(false);
  const [agents, setAgents] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [credits, setCredits] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState('grid');
  
  // New agent form
  const [newAgent, setNewAgent] = useState({ name: '', description: '', system_prompt: '' });
  const [creatingAgent, setCreatingAgent] = useState(false);

  useEffect(() => {
    fetchProjects();
    fetchTemplates();
    fetchCredits();
  }, []);

  const fetchProjects = async () => {
    try {
      const { data } = await axios.get(`${API}/projects`, { withCredentials: true });
      setProjects(data);
    } catch (error) {
      console.error('Failed to fetch projects:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchTemplates = async () => {
    try {
      const { data } = await axios.get(`${API}/templates`, { withCredentials: true });
      setTemplates(data);
    } catch (error) {
      console.error('Failed to fetch templates:', error);
    }
  };

  const fetchCredits = async () => {
    try {
      const { data } = await axios.get(`${API}/credits`, { withCredentials: true });
      setCredits(data.credits);
    } catch (error) {
      console.error('Failed to fetch credits:', error);
    }
  };

  const fetchAgents = async () => {
    try {
      const { data } = await axios.get(`${API}/agents`, { withCredentials: true });
      setAgents(data);
    } catch (error) {
      console.error('Failed to fetch agents:', error);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const { data } = await axios.get(`${API}/analytics`, { withCredentials: true });
      setAnalytics(data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    }
  };

  const createProject = async () => {
    if (!newProjectName.trim() || creating) return;
    
    setCreating(true);
    try {
      const { data } = await axios.post(`${API}/projects`, {
        name: newProjectName,
        description: '',
        template: selectedTemplate
      }, { withCredentials: true });
      
      navigate(`/builder/${data.id}`);
    } catch (error) {
      console.error('Failed to create project:', error);
    } finally {
      setCreating(false);
    }
  };

  const deleteProject = async (projectId, e) => {
    e.stopPropagation();
    if (!confirm('Delete this project?')) return;
    
    try {
      await axios.delete(`${API}/projects/${projectId}`, { withCredentials: true });
      setProjects(prev => prev.filter(p => p.id !== projectId));
    } catch (error) {
      console.error('Failed to delete project:', error);
    }
  };

  const createAgent = async () => {
    if (!newAgent.name.trim() || creatingAgent) return;
    
    setCreatingAgent(true);
    try {
      const { data } = await axios.post(`${API}/agents`, newAgent, { withCredentials: true });
      setAgents(prev => [...prev, data]);
      setNewAgent({ name: '', description: '', system_prompt: '' });
    } catch (error) {
      console.error('Failed to create agent:', error);
    } finally {
      setCreatingAgent(false);
    }
  };

  const deleteAgent = async (agentId) => {
    if (!confirm('Delete this agent?')) return;
    
    try {
      await axios.delete(`${API}/agents/${agentId}`, { withCredentials: true });
      setAgents(prev => prev.filter(a => a.id !== agentId));
    } catch (error) {
      console.error('Failed to delete agent:', error);
    }
  };

  const purchaseCredits = async (packageId) => {
    try {
      const { data } = await axios.post(`${API}/credits/checkout`, null, {
        params: { 
          package_id: packageId,
          origin_url: window.location.origin
        },
        withCredentials: true 
      });
      
      // Redirect to Stripe checkout
      if (data.url) {
        window.location.href = data.url;
      }
    } catch (error) {
      console.error('Failed to create checkout:', error);
      // Fallback to legacy purchase
      try {
        const amount = packageId === 'starter' ? 500 : packageId === 'pro' ? 1000 : 2500;
        const { data } = await axios.post(`${API}/credits/purchase`, { amount }, { withCredentials: true });
        setCredits(prev => prev + data.credits_added);
        alert(`Added ${data.credits_added} credits!`);
      } catch (e) {
        alert('Failed to purchase credits');
      }
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const filteredProjects = projects.filter(p => 
    p.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-[#050510]" data-testid="projects-page">
      {/* Header */}
      <header className="border-b border-[#1A1A2E] bg-[#0A0A14] sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Terminal size={24} weight="thin" className="text-[#00E5FF]" />
            <h1 className="font-heading text-lg tracking-tight text-white">nexcon<span className="text-[#00E5FF]">.</span>emerge</h1>
          </div>
          <div className="flex items-center gap-3">
            <button 
              onClick={() => { fetchAnalytics(); setShowAnalytics(true); }}
              className="p-2 text-[#8B9BB4] hover:text-white transition-colors"
              title="Analytics"
            >
              <ChartLine size={18} />
            </button>
            <button 
              onClick={() => { fetchAgents(); setShowAgents(true); }}
              className="p-2 text-[#8B9BB4] hover:text-white transition-colors"
              title="Custom Agents"
            >
              <Robot size={18} />
            </button>
            <button 
              onClick={() => setShowCredits(true)}
              className="flex items-center gap-1 px-2 py-1 text-xs text-[#00E5FF] border border-[#00E5FF]/30 hover:bg-[#00E5FF]/10"
            >
              <CreditCard size={14} />
              {credits} credits
            </button>
            <span className="text-[#8B9BB4] text-sm">{user?.name}</span>
            <button 
              onClick={handleLogout}
              className="p-2 text-[#8B9BB4] hover:text-[#00E5FF] transition-colors"
            >
              <SignOut size={18} />
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Top Bar */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-heading text-white mb-1">Your Projects</h2>
            <p className="text-[#8B9BB4] text-sm">Build apps with AI-powered code generation</p>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative">
              <MagnifyingGlass size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#4B5A73]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search projects..."
                className="bg-[#0F0F1A] border border-[#1A1A2E] text-white text-sm pl-9 pr-4 py-2 w-64 outline-none focus:border-[#00E5FF]/50"
              />
            </div>
            <div className="flex border border-[#1A1A2E]">
              <button
                onClick={() => setViewMode('grid')}
                className={`p-2 ${viewMode === 'grid' ? 'bg-[#1A1A2E] text-[#00E5FF]' : 'text-[#4B5A73]'}`}
              >
                <GridFour size={16} />
              </button>
              <button
                onClick={() => setViewMode('list')}
                className={`p-2 ${viewMode === 'list' ? 'bg-[#1A1A2E] text-[#00E5FF]' : 'text-[#4B5A73]'}`}
              >
                <List size={16} />
              </button>
            </div>
            <button
              onClick={() => setShowNewProject(true)}
              className="flex items-center gap-2 px-4 py-2 bg-[#00E5FF] text-black text-sm font-medium hover:bg-[#33EFFF] transition-colors"
              data-testid="new-project-button"
            >
              <Plus size={16} />
              New Project
            </button>
          </div>
        </div>

        {/* Projects Grid/List */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <CircleNotch size={32} className="text-[#00E5FF] animate-spin" />
          </div>
        ) : filteredProjects.length === 0 ? (
          <div className="text-center py-20 border border-dashed border-[#1A1A2E]">
            <Folder size={48} className="text-[#1A1A2E] mx-auto mb-4" />
            <p className="text-[#8B9BB4] mb-4">
              {searchQuery ? 'No projects found' : 'No projects yet'}
            </p>
            {!searchQuery && (
              <button
                onClick={() => setShowNewProject(true)}
                className="text-[#00E5FF] hover:underline"
              >
                Create your first project
              </button>
            )}
          </div>
        ) : viewMode === 'grid' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {filteredProjects.map(project => (
              <div
                key={project.id}
                onClick={() => navigate(`/builder/${project.id}`)}
                className="bg-[#0F0F1A] border border-[#1A1A2E] p-4 cursor-pointer hover:border-[#00E5FF]/50 transition-all group"
                data-testid={`project-${project.id}`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <Folder size={16} className="text-[#00E5FF]" />
                    <h3 className="text-white text-sm font-medium truncate">{project.name}</h3>
                  </div>
                  <button
                    onClick={(e) => deleteProject(project.id, e)}
                    className="text-[#4B5A73] hover:text-[#FF3B30] opacity-0 group-hover:opacity-100 transition-all"
                  >
                    <Trash size={14} />
                  </button>
                </div>
                <div className="flex items-center gap-2 text-[#4B5A73] text-xs">
                  <Clock size={12} />
                  <span>{new Date(project.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            {filteredProjects.map(project => (
              <div
                key={project.id}
                onClick={() => navigate(`/builder/${project.id}`)}
                className="bg-[#0F0F1A] border border-[#1A1A2E] p-3 cursor-pointer hover:border-[#00E5FF]/50 transition-all group flex items-center justify-between"
              >
                <div className="flex items-center gap-3">
                  <Folder size={16} className="text-[#00E5FF]" />
                  <h3 className="text-white text-sm">{project.name}</h3>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-[#4B5A73] text-xs">{new Date(project.created_at).toLocaleDateString()}</span>
                  <button
                    onClick={(e) => deleteProject(project.id, e)}
                    className="text-[#4B5A73] hover:text-[#FF3B30] opacity-0 group-hover:opacity-100 transition-all"
                  >
                    <Trash size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* New Project Modal */}
      {showNewProject && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowNewProject(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-6 w-full max-w-lg" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-medium text-white mb-4">Create New Project</h3>
            
            <input
              type="text"
              value={newProjectName}
              onChange={(e) => setNewProjectName(e.target.value)}
              placeholder="Project name..."
              className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white p-3 mb-4 outline-none text-sm"
              autoFocus
            />
            
            <p className="text-[#8B9BB4] text-xs mb-2">Choose a template:</p>
            <div className="grid grid-cols-2 gap-2 mb-4 max-h-48 overflow-y-auto">
              {templates.map(t => (
                <button
                  key={t.id}
                  onClick={() => setSelectedTemplate(t.id)}
                  className={`p-3 text-left border transition-colors ${
                    selectedTemplate === t.id 
                      ? 'border-[#00E5FF] bg-[#00E5FF]/10' 
                      : 'border-[#1A1A2E] hover:border-[#4B5A73]'
                  }`}
                >
                  <p className="text-white text-sm font-medium">{t.name}</p>
                  <p className="text-[#4B5A73] text-xs mt-1">{t.description}</p>
                </button>
              ))}
            </div>
            
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setShowNewProject(false)}
                className="px-4 py-2 text-[#8B9BB4] hover:text-white transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={createProject}
                disabled={creating || !newProjectName.trim()}
                className="px-4 py-2 bg-[#00E5FF] text-black font-medium hover:bg-[#33EFFF] disabled:opacity-50 transition-colors flex items-center gap-2"
              >
                {creating ? <CircleNotch size={16} className="animate-spin" /> : <Plus size={16} />}
                Create
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Custom Agents Modal */}
      {showAgents && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowAgents(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-6 w-full max-w-2xl max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-medium text-white mb-4">Custom Agents</h3>
            
            {/* Create New Agent */}
            <div className="bg-[#050510] border border-[#1A1A2E] p-4 mb-4">
              <h4 className="text-sm text-[#8B9BB4] mb-3">Create New Agent</h4>
              <input
                type="text"
                value={newAgent.name}
                onChange={(e) => setNewAgent({ ...newAgent, name: e.target.value })}
                placeholder="Agent name..."
                className="w-full bg-[#0F0F1A] border border-[#1A1A2E] text-white p-2 mb-2 outline-none text-sm"
              />
              <input
                type="text"
                value={newAgent.description}
                onChange={(e) => setNewAgent({ ...newAgent, description: e.target.value })}
                placeholder="Description..."
                className="w-full bg-[#0F0F1A] border border-[#1A1A2E] text-white p-2 mb-2 outline-none text-sm"
              />
              <textarea
                value={newAgent.system_prompt}
                onChange={(e) => setNewAgent({ ...newAgent, system_prompt: e.target.value })}
                placeholder="System prompt..."
                className="w-full bg-[#0F0F1A] border border-[#1A1A2E] text-white p-2 mb-2 outline-none text-sm h-24 resize-none"
              />
              <button
                onClick={createAgent}
                disabled={creatingAgent || !newAgent.name.trim()}
                className="px-4 py-2 bg-[#00E5FF] text-black text-sm font-medium disabled:opacity-50"
              >
                {creatingAgent ? 'Creating...' : 'Create Agent'}
              </button>
            </div>
            
            {/* Existing Agents */}
            <div className="space-y-2">
              {agents.length === 0 ? (
                <p className="text-[#4B5A73] text-center py-4">No custom agents yet</p>
              ) : (
                agents.map(agent => (
                  <div key={agent.id} className="bg-[#050510] border border-[#1A1A2E] p-3 flex justify-between items-start">
                    <div>
                      <p className="text-white text-sm font-medium">{agent.name}</p>
                      <p className="text-[#4B5A73] text-xs">{agent.description}</p>
                    </div>
                    <button onClick={() => deleteAgent(agent.id)} className="text-[#FF3B30] text-xs">Delete</button>
                  </div>
                ))
              )}
            </div>
            
            <button onClick={() => setShowAgents(false)} className="w-full mt-4 px-4 py-2 border border-[#1A1A2E] text-[#8B9BB4]">
              Close
            </button>
          </div>
        </div>
      )}

      {/* Analytics Modal */}
      {showAnalytics && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowAnalytics(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-6 w-full max-w-lg" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-medium text-white mb-4">Analytics</h3>
            
            {analytics ? (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-[#050510] border border-[#1A1A2E] p-4">
                    <p className="text-[#4B5A73] text-xs">Total Projects</p>
                    <p className="text-2xl font-bold text-white">{analytics.total_projects}</p>
                  </div>
                  <div className="bg-[#050510] border border-[#1A1A2E] p-4">
                    <p className="text-[#4B5A73] text-xs">Total Generations</p>
                    <p className="text-2xl font-bold text-[#00E5FF]">{analytics.total_generations}</p>
                  </div>
                </div>
                
                <div className="bg-[#050510] border border-[#1A1A2E] p-4">
                  <p className="text-[#8B9BB4] text-sm mb-2">Daily Activity (Last 30 days)</p>
                  <div className="flex items-end gap-1 h-24">
                    {analytics.daily_stats?.map((day, i) => (
                      <div
                        key={i}
                        className="flex-1 bg-[#00E5FF]/50 hover:bg-[#00E5FF]"
                        style={{ height: `${Math.min(100, (day.generations / 5) * 100)}%` }}
                        title={`${day._id}: ${day.generations} generations`}
                      />
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-[#4B5A73] text-center py-8">Loading...</p>
            )}
            
            <button onClick={() => setShowAnalytics(false)} className="w-full mt-4 px-4 py-2 border border-[#1A1A2E] text-[#8B9BB4]">
              Close
            </button>
          </div>
        </div>
      )}

      {/* Credits Modal */}
      {showCredits && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowCredits(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-6 w-full max-w-md" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-medium text-white mb-4">Credits</h3>
            
            <div className="bg-[#050510] border border-[#1A1A2E] p-6 text-center mb-4">
              <p className="text-4xl font-bold text-[#00E5FF]">{credits}</p>
              <p className="text-[#4B5A73] text-sm mt-1">Available Credits</p>
            </div>
            
            <p className="text-[#8B9BB4] text-sm mb-4">Purchase additional credits:</p>
            
            <div className="grid grid-cols-3 gap-2 mb-4">
              {[
                { id: 'starter', credits: 50, price: '$5' },
                { id: 'pro', credits: 100, price: '$10' },
                { id: 'enterprise', credits: 250, price: '$25' }
              ].map(pkg => (
                <button
                  key={pkg.id}
                  onClick={() => purchaseCredits(pkg.id)}
                  className="bg-[#050510] border border-[#1A1A2E] p-3 text-center hover:border-[#00E5FF]/50 transition-colors"
                >
                  <p className="text-white font-bold">{pkg.credits}</p>
                  <p className="text-[#4B5A73] text-xs">{pkg.price}</p>
                </button>
              ))}
            </div>
            
            <p className="text-[#4B5A73] text-xs text-center mb-4">1 credit = 1 code generation</p>
            
            <button onClick={() => setShowCredits(false)} className="w-full px-4 py-2 border border-[#1A1A2E] text-[#8B9BB4]">
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
