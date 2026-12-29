export default function StatCard({ label, value, sub, icon: Icon, valueClass = '' }) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <span>{label}</span>
        {Icon && <Icon size={15} className="text-muted" />}
      </div>
      <div className={`stat-value ${valueClass}`}>{value}</div>
      {sub && <div className="stat-sub">{sub}</div>}
    </div>
  );
}
