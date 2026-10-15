import React, { useState, useEffect } from 'react';
import { ShieldAlert, Lock, User, AlertCircle, ArrowRight, XCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import redCloudImg from '../assets/redcloud.png';

/**
 * Extracts a user-friendly error message from the login API error.
 */
function getLoginErrorMessage(err) {
  const status = err.response?.status;
  const detail = err.response?.data?.detail;

  // Server returned a specific error message
  if (detail && typeof detail === 'string') {
    return detail;
  }

  // Map HTTP status codes to clear messages
  switch (status) {
    case 401:
      return 'Incorrect username or password. Please try again.';
    case 422:
      return 'Invalid input. Please check your username and password format.';
    case 429:
      return 'Too many login attempts. Please wait a moment and try again.';
    case 500:
    case 502:
    case 503:
      return 'Server is temporarily unavailable. Please try again later.';
    default:
      break;
  }

  // Network error (no response received at all)
  if (err.code === 'ERR_NETWORK' || !err.response) {
    return 'Unable to connect to the server. Please check your network connection.';
  }

  return 'Authentication failed. Please verify your credentials and try again.';
}

export default function LoginPage() {
  const { login } = useAuth();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [shakeKey, setShakeKey] = useState(0);

  // Auto-dismiss error after 8 seconds
  useEffect(() => {
    if (!error) return;
    const timer = setTimeout(() => setError(null), 8000);
    return () => clearTimeout(timer);
  }, [error]);

  // Clear error when user starts typing again
  const handleIdentifierChange = (e) => {
    setIdentifier(e.target.value);
    if (error) setError(null);
  };
  const handlePasswordChange = (e) => {
    setPassword(e.target.value);
    if (error) setError(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      await login(identifier, password);
    } catch (err) {
      const message = getLoginErrorMessage(err);
      setError(message);
      setShakeKey((prev) => prev + 1); // Trigger shake animation
    } finally {
      setIsLoading(false);
    }
  };

  const inputBorderClass = error
    ? 'border-red-500/70 focus:border-red-400'
    : 'border-neutral-700 focus:border-red-500';

  return (
    <div className="relative min-h-screen bg-cyber-dark flex items-center justify-center p-4 overflow-hidden">
      {/* Blurred Background Image */}
      <div 
        className="absolute inset-0 z-0 bg-cover bg-center opacity-15 blur-sm"
        style={{ backgroundImage: `url(${redCloudImg})` }}
      />
      
      <div className="relative z-10 w-full max-w-md bg-neutral-900/90 backdrop-blur-xl border border-neutral-800 hover:border-red-500/30 rounded-2xl shadow-2xl p-8 space-y-6 transition-colors">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-red-950/40 border border-red-500/40 shadow-lg shadow-red-950/40 mb-2 overflow-hidden p-1.5">
            <img src={redCloudImg} alt="Red Cloud Logo" className="w-full h-full object-contain animate-pulse" />
          </div>
          <h1 className="text-2xl font-extrabold text-white font-mono tracking-wider">
            Red Cloud - NIPDS
          </h1>
          <p className="text-xs text-neutral-400 font-mono">
            Autonomous Intrusion Detection & Prevention Intelligence
          </p>
        </div>

        {/* Error Alert with shake animation */}
        {error && (
          <div
            key={shakeKey}
            className="p-3.5 rounded-xl bg-red-950/80 border border-red-500/60 text-red-200 text-xs font-mono flex items-start space-x-2 animate-[shake_0.5s_ease-in-out]"
            role="alert"
          >
            <XCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="font-bold text-red-300 mb-0.5">Authentication Error</p>
              <p>{error}</p>
            </div>
            <button
              onClick={() => setError(null)}
              className="text-red-400 hover:text-red-200 transition-colors shrink-0 mt-0.5"
              aria-label="Dismiss error"
            >
              <AlertCircle className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* Login Form */}
        <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
          <div>
            <label className="block text-neutral-300 font-semibold mb-1.5 uppercase">
              Username or Email
            </label>
            <div className="relative">
              <User className={`w-4 h-4 absolute left-3 top-3 ${error ? 'text-red-400/70' : 'text-neutral-500'}`} />
              <input
                type="text"
                required
                value={identifier}
                onChange={handleIdentifierChange}
                placeholder="Enter username or email"
                className={`w-full pl-9 pr-3.5 py-2.5 rounded-lg bg-neutral-950 ${inputBorderClass} border text-white placeholder-neutral-600 focus:outline-none focus:ring-1 focus:ring-red-500/50 transition-colors`}
              />
            </div>
          </div>

          <div>
            <label className="block text-neutral-300 font-semibold mb-1.5 uppercase">
              Administrator Password
            </label>
            <div className="relative">
              <Lock className={`w-4 h-4 absolute left-3 top-3 ${error ? 'text-red-400/70' : 'text-neutral-500'}`} />
              <input
                type="password"
                required
                value={password}
                onChange={handlePasswordChange}
                placeholder="••••••••••••"
                className={`w-full pl-9 pr-3.5 py-2.5 rounded-lg bg-neutral-950 ${inputBorderClass} border text-white placeholder-neutral-600 focus:outline-none focus:ring-1 focus:ring-red-500/50 transition-colors`}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-3 rounded-lg bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white font-bold tracking-wide shadow-lg shadow-red-950/60 flex items-center justify-center space-x-2 disabled:opacity-50 transition-all text-sm"
          >
            {isLoading ? (
              <>
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span>Authenticating...</span>
              </>
            ) : (
              <>
                <span>Access Cyber SOC</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
