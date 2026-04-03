import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Terminal, CircleNotch, Warning } from '@phosphor-icons/react';

function formatApiErrorDetail(detail) {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e))).filter(Boolean).join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

export default function Register() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register(email, password, name);
      navigate('/');
    } catch (err) {
      setError(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div 
      className="min-h-screen flex items-center justify-center p-4 relative"
      style={{
        backgroundImage: `linear-gradient(to bottom, rgba(5, 5, 16, 0.9), rgba(5, 5, 16, 0.95)), url('https://images.unsplash.com/photo-1771875802948-0d0f3424fe6d?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxODd8MHwxfHNlYXJjaHwxfHxkYXJrJTIwZnV0dXJpc3RpYyUyMHRlY2glMjBiYWNrZ3JvdW5kJTIwbmVvbiUyMGJsdWV8ZW58MHx8fHwxNzc1MjQ5MzU2fDA&ixlib=rb-4.1.0&q=85')`,
        backgroundSize: 'cover',
        backgroundPosition: 'center'
      }}
    >
      <div className="w-full max-w-md" data-testid="register-page">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-3 mb-4">
            <Terminal size={40} weight="thin" className="text-[#00E5FF]" />
            <h1 className="font-heading text-3xl tracking-tight text-white">nexcon<span className="text-[#00E5FF]">.</span>emerge</h1>
          </div>
          <p className="text-[#8B9BB4] text-sm font-mono uppercase tracking-[0.2em]">Multi-Agent AI Platform</p>
        </div>

        {/* Register Form */}
        <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-8">
          <h2 className="font-heading text-xl mb-6 text-white">Register Access</h2>
          
          {error && (
            <div className="flex items-center gap-2 bg-[#FF3B30]/10 border border-[#FF3B30]/30 p-3 mb-6 text-[#FF3B30] text-sm" data-testid="register-error">
              <Warning size={18} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-[#8B9BB4] text-xs font-mono uppercase tracking-[0.15em] mb-2">Operator Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] focus:ring-1 focus:ring-[#00E5FF] text-white font-mono text-sm placeholder:text-[#4B5A73] p-4 outline-none transition-colors"
                placeholder="John Doe"
                required
                data-testid="register-name-input"
              />
            </div>
            <div>
              <label className="block text-[#8B9BB4] text-xs font-mono uppercase tracking-[0.15em] mb-2">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] focus:ring-1 focus:ring-[#00E5FF] text-white font-mono text-sm placeholder:text-[#4B5A73] p-4 outline-none transition-colors"
                placeholder="operator@nexcon.ai"
                required
                data-testid="register-email-input"
              />
            </div>
            <div>
              <label className="block text-[#8B9BB4] text-xs font-mono uppercase tracking-[0.15em] mb-2">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#050510] border border-[#1A1A2E] focus:border-[#00E5FF] focus:ring-1 focus:ring-[#00E5FF] text-white font-mono text-sm placeholder:text-[#4B5A73] p-4 outline-none transition-colors"
                placeholder="••••••••"
                required
                minLength={6}
                data-testid="register-password-input"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-transparent border border-[#00E5FF] text-[#00E5FF] hover:bg-[#00E5FF]/10 hover:shadow-[0_0_15px_rgba(0,229,255,0.4)] transition-all duration-300 p-4 font-mono text-sm uppercase tracking-[0.15em] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              data-testid="register-submit-button"
            >
              {loading ? (
                <>
                  <CircleNotch size={18} className="animate-spin" />
                  Registering...
                </>
              ) : (
                'Create Access'
              )}
            </button>
          </form>

          <p className="text-center text-[#8B9BB4] text-sm mt-6">
            Already registered?{' '}
            <Link to="/login" className="text-[#00E5FF] hover:text-[#33EFFF] transition-colors" data-testid="login-link">
              Access Terminal
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
