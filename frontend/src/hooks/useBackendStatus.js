import { useState, useEffect, useCallback } from 'react';
import { getHealthCheck } from '../services/documentationService';

export function useBackendStatus() {
  const [status, setStatus] = useState('checking'); // 'online' | 'offline' | 'checking'
  const [lastChecked, setLastChecked] = useState(null);
  const [response, setResponse] = useState(null);

  const check = useCallback(async () => {
    setStatus('checking');
    try {
      const data = await getHealthCheck();
      setResponse(data);
      setStatus('online');
      setLastChecked(new Date());
    } catch {
      setStatus('offline');
      setLastChecked(new Date());
      setResponse(null);
    }
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  return { status, lastChecked, response, check };
}
