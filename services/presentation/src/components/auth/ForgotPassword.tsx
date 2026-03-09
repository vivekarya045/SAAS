import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { API_CONFIG } from '../../config/api';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMessage('');
    if (!email) return setError('Email is required');

    try {
      setIsLoading(true);
      const res = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.forgotPassword}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to request reset');

      setMessage(data.reset_token ? `Token: ${data.reset_token}` : 'If the account exists, an email was sent.');
      setIsLoading(false);
      // Optionally navigate to verify/reset page
      navigate('/verify-otp', { state: { email, flow: 'reset' } });
    } catch (err: any) {
      setIsLoading(false);
      setError(err.message || 'Request failed');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-8">
      <div className="max-w-md w-full bg-white/5 p-8 rounded-lg">
        <h2 className="text-2xl text-white mb-4">Forgot Password</h2>
        {error && <div className="text-red-400 mb-3">{error}</div>}
        {message && <div className="text-green-400 mb-3 break-words">{message}</div>}
        <form onSubmit={handleSubmit} className="space-y-4">
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="your@email.com"
            className="w-full p-3 rounded bg-white/10 text-white"
          />
          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-2 bg-purple-600 text-white rounded"
          >
            {isLoading ? 'Sending...' : 'Send reset email'}
          </button>
        </form>
      </div>
    </div>
  );
}
