import { useState, useCallback } from 'react';
import { API_BASE_URL } from '../utils/constants';

export default function useApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const request = useCallback(async (url, options = {}) => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}${url}`, options);
      const data = await response.json();

      if (!response.ok) {
        const message = data.detail || data.error || `Request failed (${response.status})`;
        setError(message);
        setLoading(false);
        throw new Error(message);
      }

      setLoading(false);
      return data;
    } catch (err) {
      if (err.name === 'TypeError' && err.message === 'Failed to fetch') {
        const message = 'Unable to connect to server. Is the backend running?';
        setError(message);
        setLoading(false);
        throw new Error(message);
      }

      // Re-throw if it's our own error from above
      if (!error && err.message) {
        setError(err.message);
      }
      setLoading(false);
      throw err;
    }
  }, []);

  return { loading, error, request };
}
