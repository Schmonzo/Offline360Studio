// Local, process-scoped API token. Never persist or forward it to other origins.
(() => {
  const nativeFetch = window.fetch.bind(window);
  let pendingToken;
  window.offline360SessionToken = () => {
    if (!pendingToken) {
      pendingToken = nativeFetch('/api/session', { cache: 'no-store', credentials: 'same-origin' })
        .then(async response => {
          if (!response.ok) throw new Error('Session unavailable');
          const data = await response.json();
          if (typeof data.token !== 'string' || !data.token) throw new Error('Invalid session');
          return data.token;
        })
        .catch(error => { pendingToken = undefined; throw error; });
    }
    return pendingToken;
  };
  window.fetch = async (input, init = {}) => {
    const url = new URL(input instanceof Request ? input.url : input, window.location.href);
    const method = String(init.method || (input instanceof Request ? input.method : 'GET')).toUpperCase();
    if (url.origin !== window.location.origin || !url.pathname.startsWith('/api/') ||
        ['GET', 'HEAD', 'OPTIONS'].includes(method)) {
      return nativeFetch(input, init);
    }
    const headers = new Headers(init.headers || (input instanceof Request ? input.headers : undefined));
    headers.set('X-Offline360-Token', await window.offline360SessionToken());
    const response = await nativeFetch(input, { ...init, headers, redirect: 'error' });
    if (response.status === 403) pendingToken = undefined;
    return response;
  };
})();
