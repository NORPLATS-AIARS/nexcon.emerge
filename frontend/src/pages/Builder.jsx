import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';
import { 
  PaperPlaneTilt, 
  Code, 
  Eye,
  Plus,
  Trash,
  CircleNotch,
  ArrowLeft,
  Download,
  FloppyDisk,
  ClockCounterClockwise,
  CaretDown,
  Gear,
  GitBranch,
  X,
  ArrowsClockwise,
  Brain,
  DeviceMobile,
  Lightning,
  Sparkle
} from '@phosphor-icons/react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Builder() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  
  const [project, setProject] = useState(null);
  const [prompt, setPrompt] = useState('');
  const [generating, setGenerating] = useState(false);
  const [activeFile, setActiveFile] = useState('App.js');
  const [previewKey, setPreviewKey] = useState(0);
  const [messages, setMessages] = useState([]);
  const [showSettings, setShowSettings] = useState(false);
  const [showVersions, setShowVersions] = useState(false);
  const [versions, setVersions] = useState([]);
  const [showNewFile, setShowNewFile] = useState(false);
  const [newFileName, setNewFileName] = useState('');
  const [systemPrompt, setSystemPrompt] = useState('');
  const [credits, setCredits] = useState(0);
  const [error, setError] = useState('');
  const [generationMode, setGenerationMode] = useState('standard'); // standard, e2, mobile
  const [showModeSelector, setShowModeSelector] = useState(false);
  const [e2Thinking, setE2Thinking] = useState(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (projectId) {
      fetchProject();
      fetchCredits();
    }
  }, [projectId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchProject = async () => {
    try {
      const { data } = await axios.get(`${API}/projects/${projectId}`, { withCredentials: true });
      setProject(data);
      setSystemPrompt(data.system_prompt || '');
      if (data.files && Object.keys(data.files).length > 0) {
        setActiveFile(Object.keys(data.files)[0]);
      }
    } catch (error) {
      console.error('Failed to fetch project:', error);
      navigate('/');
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

  const fetchVersions = async () => {
    try {
      const { data } = await axios.get(`${API}/projects/${projectId}/versions`, { withCredentials: true });
      setVersions(data);
    } catch (error) {
      console.error('Failed to fetch versions:', error);
    }
  };

  const handleGenerate = async () => {
    if (!prompt.trim() || generating) return;
    
    setError('');
    const userMessage = { role: 'user', content: prompt, mode: generationMode };
    setMessages(prev => [...prev, userMessage]);
    const currentPrompt = prompt;
    setPrompt('');
    setGenerating(true);
    setE2Thinking(null);
    
    try {
      let response;
      
      if (generationMode === 'e2') {
        // E2 Autonomous Agent
        const aiMessage = { role: 'assistant', content: '🧠 Starting E2 Agent with Ultra Thinking...', isThinking: true };
        setMessages(prev => [...prev, aiMessage]);
        
        response = await axios.post(`${API}/e2/execute`, {
          task: currentPrompt,
          project_id: projectId,
          max_iterations: 5,
          enable_thinking: true
        }, { withCredentials: true });
        
        setE2Thinking(response.data.thinking);
        setProject(prev => ({ ...prev, files: response.data.files }));
        setCredits(prev => prev - response.data.credits_used);
        
        // Update messages with E2 results
        setMessages(prev => {
          const updated = prev.filter(m => !m.isThinking);
          return [...updated, {
            role: 'assistant',
            content: `✓ E2 Agent completed in ${response.data.execution.total_iterations} iterations. Used ${response.data.credits_used} credits.`,
            thinking: response.data.thinking
          }];
        });
        
      } else if (generationMode === 'mobile') {
        // Mobile App Generation
        response = await axios.post(`${API}/generate/mobile`, {
          prompt: currentPrompt,
          project_id: projectId,
          platform: 'react-native'
        }, { withCredentials: true });
        
        setProject(prev => ({ ...prev, files: response.data.files }));
        setCredits(prev => prev - response.data.credits_used);
        
        const aiMessage = { role: 'assistant', content: `✓ Mobile app generated for ${response.data.platform}. Used ${response.data.credits_used} credits.` };
        setMessages(prev => [...prev, aiMessage]);
        
      } else {
        // Standard Generation
        response = await axios.post(`${API}/generate`, {
          prompt: currentPrompt,
          project_id: projectId
        }, { withCredentials: true });
        
        setProject(prev => ({ ...prev, files: response.data.files }));
        setCredits(response.data.credits_remaining);
        
        const aiMessage = { role: 'assistant', content: '✓ Code generated successfully!' };
        setMessages(prev => [...prev, aiMessage]);
      }
      
      setPreviewKey(k => k + 1);
      
      if (response.data.files && Object.keys(response.data.files).length > 0) {
        setActiveFile(Object.keys(response.data.files)[0]);
      }
    } catch (error) {
      console.error('Generation failed:', error);
      const errorMsg = error.response?.data?.detail || 'Failed to generate code';
      setError(errorMsg);
      setMessages(prev => [...prev.filter(m => !m.isThinking), { role: 'assistant', content: `✗ ${errorMsg}` }]);
    } finally {
      setGenerating(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleGenerate();
    }
  };

  const updateFileContent = async (content) => {
    if (!activeFile) return;
    
    setProject(prev => ({
      ...prev,
      files: { ...prev.files, [activeFile]: content }
    }));
    
    try {
      await axios.put(
        `${API}/projects/${projectId}/files/${encodeURIComponent(activeFile)}`,
        { content },
        { withCredentials: true }
      );
      setPreviewKey(k => k + 1);
    } catch (error) {
      console.error('Failed to save file:', error);
    }
  };

  const createNewFile = async () => {
    if (!newFileName.trim()) return;
    
    try {
      await axios.post(`${API}/projects/${projectId}/files`, {
        filename: newFileName,
        content: '// New file\n'
      }, { withCredentials: true });
      
      setProject(prev => ({
        ...prev,
        files: { ...prev.files, [newFileName]: '// New file\n' }
      }));
      setActiveFile(newFileName);
      setNewFileName('');
      setShowNewFile(false);
    } catch (error) {
      console.error('Failed to create file:', error);
    }
  };

  const deleteFile = async (filename) => {
    if (!confirm(`Delete ${filename}?`)) return;
    
    try {
      await axios.delete(`${API}/projects/${projectId}/files/${encodeURIComponent(filename)}`, { withCredentials: true });
      
      const newFiles = { ...project.files };
      delete newFiles[filename];
      setProject(prev => ({ ...prev, files: newFiles }));
      
      if (activeFile === filename) {
        setActiveFile(Object.keys(newFiles)[0] || '');
      }
      setPreviewKey(k => k + 1);
    } catch (error) {
      console.error('Failed to delete file:', error);
    }
  };

  const saveVersion = async () => {
    try {
      await axios.post(`${API}/projects/${projectId}/versions`, {}, { withCredentials: true });
      fetchVersions();
      alert('Version saved!');
    } catch (error) {
      console.error('Failed to save version:', error);
    }
  };

  const restoreVersion = async (version) => {
    if (!confirm(`Restore to version ${version}?`)) return;
    
    try {
      await axios.post(`${API}/projects/${projectId}/versions/${version}/restore`, {}, { withCredentials: true });
      fetchProject();
      setShowVersions(false);
      setPreviewKey(k => k + 1);
    } catch (error) {
      console.error('Failed to restore version:', error);
    }
  };

  const saveSettings = async () => {
    try {
      await axios.put(`${API}/projects/${projectId}`, {
        system_prompt: systemPrompt
      }, { withCredentials: true });
      setShowSettings(false);
    } catch (error) {
      console.error('Failed to save settings:', error);
    }
  };

  const downloadProject = () => {
    if (!project?.files) return;
    
    const content = Object.entries(project.files)
      .map(([name, code]) => `// === ${name} ===\n\n${code}`)
      .join('\n\n');
    
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${project.name || 'project'}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const forkProject = async () => {
    try {
      const { data } = await axios.post(`${API}/projects/${projectId}/fork`, {}, { withCredentials: true });
      navigate(`/builder/${data.id}`);
    } catch (error) {
      console.error('Failed to fork:', error);
    }
  };

  const previewUrl = `${process.env.REACT_APP_BACKEND_URL}/api/preview/${projectId}`;

  const getModeIcon = () => {
    switch (generationMode) {
      case 'e2': return <Brain size={14} className="text-purple-400" />;
      case 'mobile': return <DeviceMobile size={14} className="text-green-400" />;
      default: return <Lightning size={14} className="text-cyan-400" />;
    }
  };

  const getModeLabel = () => {
    switch (generationMode) {
      case 'e2': return 'E2 Agent';
      case 'mobile': return 'Mobile';
      default: return 'Standard';
    }
  };

  if (!project) {
    return (
      <div className="min-h-screen bg-[#050510] flex items-center justify-center">
        <CircleNotch size={32} className="text-[#00E5FF] animate-spin" />
      </div>
    );
  }

  return (
    <div className="h-screen bg-[#050510] flex flex-col overflow-hidden" data-testid="builder-page">
      {/* Header */}
      <header className="h-12 border-b border-[#1A1A2E] bg-[#0A0A14] flex items-center justify-between px-4 flex-shrink-0">
        <div className="flex items-center gap-3">
          <button 
            onClick={() => navigate('/')}
            className="text-[#8B9BB4] hover:text-white transition-colors"
          >
            <ArrowLeft size={18} />
          </button>
          <h1 className="font-medium text-white text-sm">{project.name}</h1>
          {project.project_type === 'mobile' && (
            <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5">Mobile</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-[#8B9BB4] px-2 py-1 bg-[#1A1A2E] rounded">
            {credits} credits
          </span>
          <button onClick={() => { fetchVersions(); setShowVersions(true); }} className="p-1.5 text-[#8B9BB4] hover:text-white border border-[#1A1A2E] hover:border-[#4B5A73]" title="Version History">
            <ClockCounterClockwise size={14} />
          </button>
          <button onClick={saveVersion} className="p-1.5 text-[#8B9BB4] hover:text-white border border-[#1A1A2E] hover:border-[#4B5A73]" title="Save Version">
            <FloppyDisk size={14} />
          </button>
          <button onClick={forkProject} className="p-1.5 text-[#8B9BB4] hover:text-white border border-[#1A1A2E] hover:border-[#4B5A73]" title="Fork">
            <GitBranch size={14} />
          </button>
          <button onClick={() => setShowSettings(true)} className="p-1.5 text-[#8B9BB4] hover:text-white border border-[#1A1A2E] hover:border-[#4B5A73]" title="Settings">
            <Gear size={14} />
          </button>
          <button onClick={downloadProject} className="flex items-center gap-1 px-2 py-1 text-xs text-[#00E5FF] border border-[#00E5FF]/50 hover:bg-[#00E5FF]/10">
            <Download size={14} />
            Export
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel - Chat */}
        <div className="w-72 border-r border-[#1A1A2E] flex flex-col bg-[#0A0A14]">
          <div className="p-3 border-b border-[#1A1A2E] flex items-center justify-between">
            <h2 className="text-xs font-mono text-[#8B9BB4] uppercase tracking-wider">AI Assistant</h2>
            {/* Mode Selector */}
            <div className="relative">
              <button
                onClick={() => setShowModeSelector(!showModeSelector)}
                className="flex items-center gap-1 px-2 py-1 text-xs bg-[#1A1A2E] hover:bg-[#252538] transition-colors"
              >
                {getModeIcon()}
                <span className="text-white">{getModeLabel()}</span>
                <CaretDown size={10} className="text-[#4B5A73]" />
              </button>
              {showModeSelector && (
                <div className="absolute right-0 top-full mt-1 bg-[#0F0F1A] border border-[#1A1A2E] z-10 min-w-[140px]">
                  <button onClick={() => { setGenerationMode('standard'); setShowModeSelector(false); }} className="w-full flex items-center gap-2 px-3 py-2 text-xs text-left hover:bg-[#1A1A2E]">
                    <Lightning size={14} className="text-cyan-400" />
                    <div>
                      <p className="text-white">Standard</p>
                      <p className="text-[#4B5A73]">1 credit</p>
                    </div>
                  </button>
                  <button onClick={() => { setGenerationMode('e2'); setShowModeSelector(false); }} className="w-full flex items-center gap-2 px-3 py-2 text-xs text-left hover:bg-[#1A1A2E]">
                    <Brain size={14} className="text-purple-400" />
                    <div>
                      <p className="text-white">E2 Agent</p>
                      <p className="text-[#4B5A73]">2-10 credits</p>
                    </div>
                  </button>
                  <button onClick={() => { setGenerationMode('mobile'); setShowModeSelector(false); }} className="w-full flex items-center gap-2 px-3 py-2 text-xs text-left hover:bg-[#1A1A2E]">
                    <DeviceMobile size={14} className="text-green-400" />
                    <div>
                      <p className="text-white">Mobile App</p>
                      <p className="text-[#4B5A73]">3 credits</p>
                    </div>
                  </button>
                </div>
              )}
            </div>
          </div>
          
          {/* E2 Thinking Display */}
          {e2Thinking && (
            <div className="p-3 border-b border-[#1A1A2E] bg-purple-500/5">
              <div className="flex items-center gap-2 mb-2">
                <Sparkle size={14} className="text-purple-400" />
                <span className="text-xs text-purple-400 font-mono">Ultra Thinking</span>
              </div>
              <p className="text-xs text-[#8B9BB4]">{e2Thinking.understanding?.substring(0, 150)}...</p>
              {e2Thinking.confidence && (
                <p className="text-xs text-purple-400 mt-1">Confidence: {(e2Thinking.confidence * 100).toFixed(0)}%</p>
              )}
            </div>
          )}
          
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            {messages.length === 0 && (
              <div className="text-center text-[#4B5A73] text-xs py-6">
                <p>Describe what you want to build</p>
                <p className="mt-1 text-[#3B4A63]">Mode: {getModeLabel()}</p>
              </div>
            )}
            {messages.map((msg, i) => (
              <div 
                key={i} 
                className={`${msg.role === 'user' 
                  ? 'bg-[#0F0F1A] border border-[#1A1A2E] ml-2' 
                  : msg.isThinking ? 'border-l-2 border-purple-500 pl-2 mr-2 animate-pulse' : 'border-l-2 border-[#00E5FF] pl-2 mr-2'
                } p-2 text-xs`}
              >
                {msg.mode && (
                  <span className="text-[#4B5A73] text-[10px] block mb-1">{msg.mode.toUpperCase()}</span>
                )}
                <p className={msg.role === 'user' ? 'text-white' : 'text-[#8B9BB4]'}>
                  {msg.content}
                </p>
              </div>
            ))}
            {generating && (
              <div className="flex items-center gap-2 text-[#00E5FF] text-xs">
                <CircleNotch size={14} className="animate-spin" />
                <span>{generationMode === 'e2' ? 'E2 Agent working...' : 'Generating...'}</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
          
          {/* Input */}
          <div className="p-3 border-t border-[#1A1A2E]">
            {error && (
              <div className="text-xs text-red-400 mb-2 p-2 bg-red-400/10 border border-red-400/20">
                {error}
              </div>
            )}
            <div className="relative">
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={generationMode === 'e2' ? 'Describe your task for E2 Agent...' : generationMode === 'mobile' ? 'Describe your mobile app...' : 'Describe your app...'}
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white text-xs p-3 pr-10 resize-none h-20 outline-none font-mono placeholder:text-[#4B5A73]"
                disabled={generating}
              />
              <button
                onClick={handleGenerate}
                disabled={generating || !prompt.trim()}
                className="absolute right-2 bottom-2 p-1.5 text-[#00E5FF] hover:bg-[#00E5FF]/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <PaperPlaneTilt size={16} />
              </button>
            </div>
          </div>
        </div>

        {/* Center Panel - Code Editor */}
        <div className="flex-1 flex flex-col border-r border-[#1A1A2E]">
          <div className="h-9 border-b border-[#1A1A2E] flex items-center px-1 gap-1 overflow-x-auto bg-[#0A0A14]">
            {project.files && Object.keys(project.files).map(filename => (
              <div
                key={filename}
                className={`group flex items-center gap-1 px-2 py-1 text-xs font-mono whitespace-nowrap transition-colors ${
                  activeFile === filename 
                    ? 'bg-[#1A1A2E] text-[#00E5FF]' 
                    : 'text-[#8B9BB4] hover:text-white hover:bg-[#0F0F1A]'
                }`}
              >
                <button onClick={() => setActiveFile(filename)} className="flex items-center gap-1">
                  <Code size={12} />
                  {filename}
                </button>
                <button
                  onClick={(e) => { e.stopPropagation(); deleteFile(filename); }}
                  className="opacity-0 group-hover:opacity-100 hover:text-red-400 ml-1"
                >
                  <X size={10} />
                </button>
              </div>
            ))}
            <button onClick={() => setShowNewFile(true)} className="p-1 text-[#4B5A73] hover:text-[#00E5FF]" title="New File">
              <Plus size={14} />
            </button>
          </div>
          
          <div className="flex-1 overflow-auto bg-[#050510]">
            <textarea
              value={project.files?.[activeFile] || ''}
              onChange={(e) => updateFileContent(e.target.value)}
              className="w-full h-full bg-transparent text-[#E0E0E0] font-mono text-xs p-4 resize-none outline-none leading-relaxed"
              spellCheck={false}
            />
          </div>
        </div>

        {/* Right Panel - Preview */}
        <div className="w-[45%] flex flex-col bg-[#0A0A14]">
          <div className="h-9 border-b border-[#1A1A2E] flex items-center justify-between px-3">
            <div className="flex items-center gap-2">
              <Eye size={14} className="text-[#00E5FF]" />
              <span className="text-xs font-mono text-[#8B9BB4] uppercase tracking-wider">Preview</span>
            </div>
            <button onClick={() => setPreviewKey(k => k + 1)} className="p-1 text-[#8B9BB4] hover:text-white" title="Refresh">
              <ArrowsClockwise size={14} />
            </button>
          </div>
          <div className="flex-1 bg-white">
            <iframe
              key={previewKey}
              src={previewUrl}
              className="w-full h-full border-0"
              title="Preview"
              sandbox="allow-scripts allow-same-origin"
            />
          </div>
        </div>
      </div>

      {/* Modals */}
      {showNewFile && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowNewFile(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4 w-80" onClick={e => e.stopPropagation()}>
            <h3 className="text-sm font-medium text-white mb-3">Create New File</h3>
            <input
              type="text"
              value={newFileName}
              onChange={(e) => setNewFileName(e.target.value)}
              placeholder="filename.js"
              className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white p-2 mb-3 outline-none font-mono text-sm"
              autoFocus
              onKeyDown={(e) => e.key === 'Enter' && createNewFile()}
            />
            <div className="flex gap-2 justify-end">
              <button onClick={() => setShowNewFile(false)} className="px-3 py-1.5 text-sm text-[#8B9BB4]">Cancel</button>
              <button onClick={createNewFile} className="px-3 py-1.5 text-sm bg-[#00E5FF] text-black">Create</button>
            </div>
          </div>
        </div>
      )}

      {showSettings && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowSettings(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4 w-[500px] max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <h3 className="text-sm font-medium text-white mb-4">Project Settings</h3>
            
            <div className="mb-4">
              <label className="block text-xs text-[#8B9BB4] mb-2">Custom System Prompt</label>
              <textarea
                value={systemPrompt}
                onChange={(e) => setSystemPrompt(e.target.value)}
                placeholder="Override the default AI behavior..."
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white p-3 outline-none font-mono text-xs h-32 resize-none"
              />
              <p className="text-[#4B5A73] text-xs mt-1">Leave empty to use default prompt</p>
            </div>
            
            <div className="flex gap-2 justify-end">
              <button onClick={() => setShowSettings(false)} className="px-3 py-1.5 text-sm text-[#8B9BB4]">Cancel</button>
              <button onClick={saveSettings} className="px-3 py-1.5 text-sm bg-[#00E5FF] text-black">Save</button>
            </div>
          </div>
        </div>
      )}

      {showVersions && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowVersions(false)}>
          <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-4 w-96 max-h-[60vh]" onClick={e => e.stopPropagation()}>
            <h3 className="text-sm font-medium text-white mb-4">Version History</h3>
            
            <div className="space-y-2 max-h-[40vh] overflow-y-auto">
              {versions.length === 0 ? (
                <p className="text-[#4B5A73] text-sm text-center py-4">No versions saved yet</p>
              ) : (
                versions.map(v => (
                  <div key={v.version} className="flex items-center justify-between p-2 bg-[#050510] border border-[#1A1A2E]">
                    <div>
                      <p className="text-white text-sm">Version {v.version}</p>
                      <p className="text-[#4B5A73] text-xs">{new Date(v.created_at).toLocaleString()}</p>
                    </div>
                    <button onClick={() => restoreVersion(v.version)} className="text-xs text-[#00E5FF] hover:underline">
                      Restore
                    </button>
                  </div>
                ))
              )}
            </div>
            
            <button onClick={() => setShowVersions(false)} className="w-full mt-4 px-3 py-2 text-sm text-[#8B9BB4] border border-[#1A1A2E]">
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
