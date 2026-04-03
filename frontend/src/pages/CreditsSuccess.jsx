import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { CheckCircle, CircleNotch, XCircle } from '@phosphor-icons/react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function CreditsSuccess() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('loading');
  const [creditsAdded, setCreditsAdded] = useState(0);

  useEffect(() => {
    const sessionId = searchParams.get('session_id');
    if (sessionId) {
      checkPaymentStatus(sessionId);
    } else {
      setStatus('error');
    }
  }, [searchParams]);

  const checkPaymentStatus = async (sessionId) => {
    try {
      const { data } = await axios.get(`${API}/credits/status/${sessionId}`, { withCredentials: true });
      
      if (data.status === 'completed') {
        setStatus('success');
        setCreditsAdded(data.credits_added || 0);
      } else {
        // Poll for a bit in case webhook hasn't processed yet
        setTimeout(() => checkPaymentStatus(sessionId), 2000);
      }
    } catch (error) {
      console.error('Failed to check status:', error);
      setStatus('error');
    }
  };

  return (
    <div className="min-h-screen bg-[#050510] flex items-center justify-center">
      <div className="bg-[#0F0F1A] border border-[#1A1A2E] p-8 max-w-md text-center">
        {status === 'loading' && (
          <>
            <CircleNotch size={48} className="text-[#00E5FF] animate-spin mx-auto mb-4" />
            <h1 className="text-xl font-bold text-white mb-2">Processing Payment</h1>
            <p className="text-[#8B9BB4]">Please wait while we confirm your purchase...</p>
          </>
        )}
        
        {status === 'success' && (
          <>
            <CheckCircle size={48} className="text-green-400 mx-auto mb-4" />
            <h1 className="text-xl font-bold text-white mb-2">Payment Successful!</h1>
            <p className="text-[#8B9BB4] mb-4">
              {creditsAdded > 0 ? `${creditsAdded} credits have been added to your account.` : 'Your credits have been added.'}
            </p>
            <button
              onClick={() => navigate('/')}
              className="w-full px-4 py-2 bg-[#00E5FF] text-black font-medium"
            >
              Continue Building
            </button>
          </>
        )}
        
        {status === 'error' && (
          <>
            <XCircle size={48} className="text-red-400 mx-auto mb-4" />
            <h1 className="text-xl font-bold text-white mb-2">Something Went Wrong</h1>
            <p className="text-[#8B9BB4] mb-4">
              We couldn't verify your payment. If you were charged, please contact support.
            </p>
            <button
              onClick={() => navigate('/')}
              className="w-full px-4 py-2 border border-[#1A1A2E] text-[#8B9BB4]"
            >
              Go Back
            </button>
          </>
        )}
      </div>
    </div>
  );
}
