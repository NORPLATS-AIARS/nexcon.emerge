import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';
import { 
  PaperPlaneTilt, 
  Code, 
  Eye,
  Files,
  Plus,
  Trash,
  CaretRight,
  CircleNotch,
  ArrowLeft,
  FloppyDisk,
  Download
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
  const [showPreview, setShowPreview] = useState(true);
  const [previewKey, setPreviewKey] = useState(0);
  const [messages, setMessages] = useState([]);
  const textareaRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (projectId) {
      fetchProject();
    }
  }, [projectId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchProject = async () => {
    try {
      const { data } = await axios.get(`${API}/projects/${projectId}`, { withCredentials: true });
      setProject(data);
      if (data.files && Object.keys(data.files).length > 0) {
        setActiveFile(Object.keys(data.files)[0]);
      }
    } catch (error) {
      console.error('Failed to fetch project:', error);
      navigate('/');
    }
  };

  const handleGenerate = async () => {
    if (!prompt.trim() || generating) return;
    
    const userMessage = { role: 'user', content: prompt };
    setMessages(prev => [...prev, userMessage]);
    setPrompt('');
    setGenerating(true);
    
    try {
      const { data } = await axios.post(`${API}/generate`, {
        prompt: prompt,
        project_id: projectId
      }, { withCredentials: true });
      
      setProject(prev => ({ ...prev, files: data.files }));
      setPreviewKey(k => k + 1);
      
      const aiMessage = { role: 'assistant', content: 'Code generated successfully! Check the preview.' };
      setMessages(prev => [...prev, aiMessage]);
      
      if (data.files && Object.keys(data.files).length > 0) {
        setActiveFile(Object.keys(data.files)[0]);
      }
    } catch (error) {
      console.error('Generation failed:', error);
      const errorMessage = { role: 'assistant', content: 'Failed to generate code. Please try again.' };
      setMessages(prev => [...prev, errorMessage]);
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

  const previewUrl = `${process.env.REACT_APP_BACKEND_URL}/api/preview/${projectId}`;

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
      <header className="h-14 border-b border-[#1A1A2E] bg-[#0F0F1A] flex items-center justify-between px-4 flex-shrink-0">
        <div className="flex items-center gap-4">
          <button 
            onClick={() => navigate('/')}
            className="text-[#8B9BB4] hover:text-white transition-colors"
            data-testid="back-button"
          >
            <ArrowLeft size={20} />
          </button>
          <h1 className="font-heading text-lg text-white">{project.name}</h1>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={downloadProject}
            className="flex items-center gap-2 px-3 py-1.5 text-sm text-[#8B9BB4] hover:text-white border border-[#1A1A2E] hover:border-[#4B5A73] transition-colors"
            data-testid="download-button"
          >
            <Download size={16} />
            Export
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel - Chat */}
        <div className="w-80 border-r border-[#1A1A2E] flex flex-col bg-[#0A0A14]">
          <div className="p-3 border-b border-[#1A1A2E]">
            <h2 className="text-xs font-mono text-[#8B9BB4] uppercase tracking-wider">AI Assistant</h2>
          </div>
          
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center text-[#4B5A73] text-sm py-8">
                <p>Describe what you want to build</p>
                <p className="text-xs mt-2">e.g. "Create a todo app with dark theme"</p>
              </div>
            )}
            {messages.map((msg, i) => (
              <div 
                key={i} 
                className={`${msg.role === 'user' 
                  ? 'bg-[#0F0F1A] border border-[#1A1A2E] ml-4' 
                  : 'border-l-2 border-[#00E5FF] pl-3 mr-4'
                } p-3 text-sm`}
              >
                <p className={msg.role === 'user' ? 'text-white' : 'text-[#8B9BB4]'}>
                  {msg.content}
                </p>
              </div>
            ))}
            {generating && (
              <div className="flex items-center gap-2 text-[#00E5FF] text-sm">
                <CircleNotch size={16} className="animate-spin" />
                <span>Generating code...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
          
          {/* Input */}
          <div className="p-3 border-t border-[#1A1A2E]">
            <div className="relative">
              <textarea
                ref={textareaRef}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Describe your app..."
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] text-white text-sm p-3 pr-10 resize-none h-20 outline-none font-mono placeholder:text-[#4B5A73]"
                disabled={generating}
                data-testid="prompt-input"
              />
              <button
                onClick={handleGenerate}
                disabled={generating || !prompt.trim()}
                className="absolute right-2 bottom-2 p-2 text-[#00E5FF] hover:bg-[#00E5FF]/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                data-testid="generate-button"
              >
                <PaperPlaneTilt size={18} />
              </button>
            </div>
          </div>
        </div>

        {/* Center Panel - Code Editor */}
        <div className="flex-1 flex flex-col border-r border-[#1A1A2E]">
          {/* File Tabs */}
          <div className="h-10 border-b border-[#1A1A2E] flex items-center px-2 gap-1 overflow-x-auto bg-[#0A0A14]">
            {project.files && Object.keys(project.files).map(filename => (
              <button
                key={filename}
                onClick={() => setActiveFile(filename)}
                className={`px-3 py-1.5 text-xs font-mono flex items-center gap-2 whitespace-nowrap transition-colors ${
                  activeFile === filename 
                    ? 'bg-[#1A1A2E] text-[#00E5FF] border-t-2 border-[#00E5FF]' 
                    : 'text-[#8B9BB4] hover:text-white hover:bg-[#0F0F1A]'
                }`}
                data-testid={`file-tab-${filename}`}
              >
                <Code size={14} />
                {filename}
              </button>
            ))}
          </div>
          
          {/* Code Content */}
          <div className="flex-1 overflow-auto bg-[#050510]">
            <textarea
              value={project.files?.[activeFile] || ''}
              onChange={(e) => updateFileContent(e.target.value)}
              className="w-full h-full bg-transparent text-[#E0E0E0] font-mono text-sm p-4 resize-none outline-none leading-relaxed"
              spellCheck={false}
              data-testid="code-editor"
            />
          </div>
        </div>

        {/* Right Panel - Preview */}
        <div className="w-[45%] flex flex-col bg-[#0A0A14]">
          <div className="h-10 border-b border-[#1A1A2E] flex items-center justify-between px-4">
            <div className="flex items-center gap-2">
              <Eye size={16} className="text-[#00E5FF]" />
              <span className="text-xs font-mono text-[#8B9BB4] uppercase tracking-wider">Preview</span>
            </div>
            <button
              onClick={() => setPreviewKey(k => k + 1)}
              className="text-xs text-[#8B9BB4] hover:text-white"
              data-testid="refresh-preview"
            >
              Refresh
            </button>
          </div>
          <div className="flex-1 bg-white">
            <iframe
              key={previewKey}
              src={previewUrl}
              className="w-full h-full border-0"
              title="Preview"
              sandbox="allow-scripts allow-same-origin"
              data-testid="preview-iframe"
            />
          </div>
        </div>
      </div>
    </div>
  );
}
