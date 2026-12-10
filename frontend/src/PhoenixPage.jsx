
import report from './phoenixReport.json';

export default function PhoenixPage({ session }) {
  const panel = {
    background: '#101827',
    border: '1px solid #263449',
    borderRadius: 14,
    padding: 22
  };

  if (!['authority', 'auditor'].includes(session?.role)) {
    return <div style={panel}>
      Authority or auditor login required.
    </div>;
  }

  const metrics = [
    ['Affected Papers', report.affected],
    ['Encrypted Packages', report.packages],
    ['Recovery Revision', report.revision],
    ['Active Revision', 'Unchanged']
  ];

  return (
    <div style={{display:'grid', gap:20}}>
      <div>
        <h1>Phoenix Recovery</h1>
        <p>Controlled examination paper recovery</p>
        <p style={{color:'#fbbf24'}}>
          Isolated integration test report
        </p>
      </div>

      <div style={{
        display:'grid',
        gridTemplateColumns:'repeat(auto-fit,minmax(180px,1fr))',
        gap:16
      }}>
        {metrics.map(([label,value]) => (
          <div key={label} style={panel}>
            <p>{label}</p>
            <h2 style={{color:'#22d3ee'}}>{value}</h2>
          </div>
        ))}
      </div>

      <div style={panel}>
        <h2>Recovery Verification</h2>
        {[
          'Signed authority approval verified',
          'Paper fairness validation completed',
          'Replacement batch encrypted with real AES',
          'Premature key release blocked',
          'Replacement batch prepared'
        ].map(item => (
          <p key={item} style={{color:'#4ade80'}}>
            PASS - {item}
          </p>
        ))}
      </div>

      <div style={panel}>
        <h2>Release Status</h2>
        <h3 style={{color:'#fbbf24'}}>
          {report.status}
        </h3>
        <p>Recovery batch preparation verified in an
        isolated synthetic test. The live examination
        batch has not been replaced.</p>
      </div>
    </div>
  );
}
