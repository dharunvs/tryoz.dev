const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number=v=>new Intl.NumberFormat().format(v||0), bytes=v=>{if(v===null||v===undefined)return '—';const u=['B','KB','MB','GB'];let i=0;while(v>=1024&&i<3){v/=1024;i++}return `${v.toFixed(i?1:0)} ${u[i]}`};
const copy=v=>`<button class="copy" data-copy="${esc(v)}" title="Copy full value">Copy</button>`;
export function bindCopy(root=document){ root.querySelectorAll('[data-copy]').forEach(button=>button.onclick=()=>navigator.clipboard?.writeText(button.dataset.copy)); }
/** Renders a compact, expandable immutable selection report for all preflight pages. */
export function renderPreflight(preflight){
 const r=preflight.report||{}, counts=r.counts||{}, docs=r.documentation||[], decisions=r.decisions||[];
 const selected=decisions.filter(d=>d.selected), excluded=decisions.filter(d=>!d.selected);
 const groups=excluded.reduce((a,d)=>((a[d.reason_code]??=[]).push(d),a),{});
 return `<section class="preflight-report"><h2>Preflight report</h2><p><strong>${esc(preflight.status.replaceAll('_',' '))}</strong> · expires ${esc(new Date(preflight.expires_at).toLocaleString())}</p>
 <div class="report-grid"><div>Commit<br><code title="${esc(preflight.resolved_commit)}">${esc(preflight.resolved_commit.slice(0,12))}…</code>${copy(preflight.resolved_commit)}</div><div>Manifest digest<br><code title="${esc(preflight.manifest_digest)}">${esc(preflight.manifest_digest.slice(0,12))}…</code>${copy(preflight.manifest_digest)}</div><div>Selected files<br><b>${number(counts.selected_file_count)}</b></div><div>Rejected files<br><b>${number(counts.rejected_file_count)}</b></div><div>Selected bytes<br><b>${bytes(counts.total_bytes)}</b></div><div>Estimated chunks / requests<br><b>${number(counts.estimated_chunks)} / ${number(counts.estimated_embedding_requests)}</b></div></div>
 <h3>Documentation units</h3>${docs.length?docs.map(d=>`<div class="unit"><b>${esc(d.system||d.framework||'Documentation')}</b> · confidence ${esc(d.confidence??'—')}<br>Roots: ${esc((d.roots||[]).join(', ')||'—')} · ${esc(d.language||'unclassified')} ${esc(d.version||'')}</div>`).join(''):'<p>No documentation system detected.</p>'}
 ${r.warnings?.length?`<h3>Warnings</h3><ul>${r.warnings.map(v=>`<li>${esc(v)}</li>`).join('')}</ul>`:''}
 ${r.limit_violation_details?.length?`<h3>Approval required</h3><ul>${r.limit_violation_details.map(v=>`<li><code>${esc(v.code)}</code> — ${esc(v.message)}</li>`).join('')}</ul>`:''}
 <details><summary>Included paths (${number(selected.length)})</summary><ul>${selected.slice(0,100).map(d=>`<li>${esc(d.path)}</li>`).join('')}</ul></details><details><summary>Excluded paths (${number(excluded.length)})</summary>${Object.entries(groups).map(([reason,items])=>`<p><b>${esc(reason)}</b>: ${items.slice(0,25).map(d=>esc(d.path)).join(', ')}</p>`).join('')}</details></section>`;
}
