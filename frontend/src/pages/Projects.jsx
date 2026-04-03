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
  CircleNotch
} from '@phosphor-icons/react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Projects() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [showNewProject, setShowNewProject] = useState(false);

  useEffect(() => {
    fetchProjects();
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

  const createProject = async () => {
    if (!newProjectName.trim() || creating) return;
    
    setCreating(true);
    try {
      const { data } = await axios.post(`${API}/projects`, {
        name: newProjectName,
        description: ''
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

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-[#050510]" data-testid="projects-page">
      {/* Header */}
      <header className="border-b border-[#1A1A2E] bg-[#0F0F1A]/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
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

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-6 py-12">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-heading text-white mb-2">Your Projects</h2>
            <p className="text-[#8B9BB4] text-sm">Build apps with AI-powered code generation</p>
          </div>
          <button
            onClick={() => setShowNewProject(true)}
            className="flex items-center gap-2 px-4 py-2 bg-transparent border border-[#00E5FF] text-[#00E5FF] hover:bg-[#00E5FF]/10 hover:shadow-[0_0_15px_rgba(0,229,255,0.4)] transition-all duration-300 font-mono text-sm"
            data-testid="new-project-button"
          >
            <Plus size={18} />
            New Project
          </button>
        </div>

        {/* New Project Modal */}
        {showNewProject && (
          <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowNewProject(false)}>
            <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-6 w-full max-w-md" onClick={e => e.stopPropagation()}>
              <h3 className="text-lg font-heading text-white mb-4">Create New Project</h3>
              <input
                type="text"
                value={newProjectName}
                onChange={(e) => setNewProjectName(e.target.value)}
                placeholder="Project name..."
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white p-3 mb-4 outline-none font-mono text-sm"
                autoFocus
                onKeyDown={(e) => e.key === 'Enter' && createProject()}
                data-testid="new-project-name-input"
              />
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
                  className="px-4 py-2 bg-[#00E5FF] text-[#050510] font-medium hover:bg-[#33EFFF] disabled:opacity-50 transition-colors flex items-center gap-2"
                  data-testid="create-project-button"
                >
                  {creating ? <CircleNotch size={16} className="animate-spin" /> : <Plus size={16} />}
                  Create
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Projects Grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <CircleNotch size={32} className="text-[#00E5FF] animate-spin" />
          </div>
        ) : projects.length === 0 ? (
          <div className="text-center py-20 border border-dashed border-[#1A1A2E]">
            <Folder size={48} className="text-[#1A1A2E] mx-auto mb-4" />
            <p className="text-[#8B9BB4] mb-4">No projects yet</p>
            <button
              onClick={() => setShowNewProject(true)}
              className="text-[#00E5FF] hover:underline"
            >
              Create your first project
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map(project => (
              <div
                key={project.id}
                onClick={() => navigate(`/builder/${project.id}`)}
                className="bg-[#0F0F1A] border border-[#1A1A2E] p-5 cursor-pointer hover:border-[#00E5FF]/50 hover:shadow-[0_0_20px_rgba(0,229,255,0.1)] transition-all duration-300 group"
                data-testid={`project-${project.id}`}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Folder size={20} className="text-[#00E5FF]" />
                    <h3 className="text-white font-medium truncate">{project.name}</h3>
                  </div>
                  <button
                    onClick={(e) => deleteProject(project.id, e)}
                    className="text-[#4B5A73] hover:text-[#FF3B30] opacity-0 group-hover:opacity-100 transition-all"
                    data-testid={`delete-project-${project.id}`}
                  >
                    <Trash size={16} />
                  </button>
                </div>
                <p className="text-[#8B9BB4] text-sm mb-4 line-clamp-2">
                  {project.description || 'No description'}
                </p>
                <div className="flex items-center gap-2 text-[#4B5A73] text-xs">
                  <Clock size={12} />
                  <span>{new Date(project.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
