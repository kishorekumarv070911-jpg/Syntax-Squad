
import { useEffect, useState } from 'react';
import {
  getOwnershipStatus,
  revokeAccount,
  transferOwnership
} from './services/api';

export default function OwnershipPanel({ session }) {
  const [status, setStatus] = useState(null);
  const [username, setUsername] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const token = session?.token;
  const authority = session?.role === 'authority';

  async function refresh() {
    try {
      setStatus(await getOwnershipStatus(token));
    } catch (error) {
      setMessage(error.message);
    }
  }

  useEffect(() => {
    if (authority && token) refresh();
  }, [authority, token]);

  if (!authority) return null;

  async function execute(action) {
    setBusy(true);
    setMessage('');

    try {
      const result = await action();
      setMessage(JSON.stringify(result, null, 2));
      await refresh();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  const panel = {
    background: '#101827',
    border: '1px solid #263449',
    borderRadius: 14,
    padding: 22,
    marginTop: 20
  };

  const button = {
    padding: '12px 18px',
    borderRadius: 8,
    background: '#991b1b',
    color: 'white',
    border: 'none',
    cursor: 'pointer'
  };

  return (
    <section style={panel}>
      <h2>Ghost Ownership</h2>
      <p>Examination Authority Access Control</p>

      <p style={{color:'#22d3ee'}}>
        {status?.status || 'Status unavailable'}
      </p>

      <div style={{
        display:'grid',
        gridTemplateColumns:'repeat(auto-fit,minmax(140px,1fr))',
        gap:15
      }}>
        {[
          ['Active Accounts', status?.active_accounts],
          ['Revoked Accounts', status?.revoked_accounts],
          ['Active Developers', status?.active_developers],
          ['Developer Access',
            status ? (
              status.developer_access_locked
                ? 'LOCKED' : 'ENABLED'
            ) : null]
        ].map(([label, value]) => (
          <div key={label} style={panel}>
            <p>{label}</p>
            <h3>{value ?? '--'}</h3>
          </div>
        ))}
      </div>

      <div style={panel}>
        <h3>Account Revocation</h3>
        <input
          value={username}
          placeholder="Account username"
          onChange={e => setUsername(e.target.value)}
          style={{padding:12, marginRight:10}}
        />
        <button
          style={button}
          disabled={busy || !username.trim()}
          onClick={() => {
            if (window.confirm(
              'Revoke this account and its active sessions?'
            )) {
              execute(() =>
                revokeAccount(token, username.trim())
              );
            }
          }}
        >
          Revoke Account
        </button>
      </div>

      <div style={panel}>
        <h3>Authority Ownership Transfer</h3>
        <p>Disable all developer application access.</p>
        <button
          style={button}
          disabled={busy || !status ||
            status.developer_access_locked}
          onClick={() => {
            if (window.confirm(
              'Disable developer access for this running demo?'
            )) {
              execute(() => transferOwnership(token));
            }
          }}
        >
          Transfer Ownership
        </button>
      </div>

      {message && <pre style={{
        whiteSpace:'pre-wrap',
        overflowWrap:'anywhere'
      }}>{message}</pre>}

      <p style={{color:'#fbbf24'}}>
        Demo limitation: ownership changes apply to the
        running backend only and reset on restart.
      </p>
    </section>
  );
}
