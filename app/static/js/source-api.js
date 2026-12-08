/** Shared source/preflight API.  Errors retain a stable code for state transitions. */
export class ApiError extends Error { constructor(message, code=null, status=0) { super(message); this.code=code; this.status=status; } }
async function request(url, options={}) {
  const response = await fetch(url, {headers:{'Content-Type':'application/json', ...(options.headers||{})}, ...options});
  let body=null; try { body=await response.json(); } catch (_) {}
  if (!response.ok) { const detail=body?.detail; throw new ApiError(typeof detail==='object' ? detail.message : detail || 'Request failed.', typeof detail==='object' ? detail.code : null, response.status); }
  return body;
}
export const createPreflight=config=>request('/sources/preflights',{method:'POST',body:JSON.stringify(config)});
export const getPreflight=id=>request(`/sources/preflights/${encodeURIComponent(id)}`);
export const approvePreflight=(id,accepted_violations)=>request(`/sources/preflights/${encodeURIComponent(id)}/approve`,{method:'POST',body:JSON.stringify({accepted_violations})});
export const createSource=config=>request('/sources',{method:'POST',body:JSON.stringify(config)});
export const startSync=(sourceId,preflightId)=>request(`/sources/${encodeURIComponent(sourceId)}/syncs`,{method:'POST',body:JSON.stringify(preflightId?{preflight_id:preflightId}:{})});
export const getSync=(sourceId,runId)=>request(`/sources/${encodeURIComponent(sourceId)}/syncs/${encodeURIComponent(runId)}`);
export const cancelSync=(sourceId,runId)=>request(`/sources/${encodeURIComponent(sourceId)}/syncs/${encodeURIComponent(runId)}/cancel`,{method:'POST'});
