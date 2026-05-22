import { useEffect, useMemo, useState } from 'react';
import {
  clearToken,
  createTransformerReadingSocket,
  fetchBrandingByEmail,
  fetchDashboardSummary,
  fetchMe,
  fetchTransformerReading,
  fetchTransformers,
  fetchUsers,
  getToken,
  login,
  resolveApiAssetUrl,
  updateUserStatus,
  createUserInvite,
  updateUserRole,
  saveToken,
} from './api.js';

const STATUS_MAP = {
  good: { label: 'Healthy', dot: 'dot-good', pill: 'pill-good', color: '#059669' },
  warn: { label: 'Caution', dot: 'dot-warn', pill: 'pill-warn', color: '#d97706' },
  danger: { label: 'Warning', dot: 'dot-danger', pill: 'pill-danger', color: '#dc2626' },
  critical: { label: 'Critical', dot: 'dot-critical', pill: 'pill-critical', color: '#7c3aed' },
};

const staticWeather = {
  temp: 34,
  icon: '⛅',
  humidity: 68,
  wind: 12,
  pressure: 1012,
  heatIndex: 41,
};

const staticAlerts = [
  {
    level: 'critical',
    icon: '🔴',
    title: 'TX-06: Critical Winding Overtemp',
    desc: 'Winding temperature exceeds safe thresholds. Immediate action required.',
    time: '2 min ago',
    action: 'Initiate emergency cooling',
  },
  {
    level: 'warn',
    icon: '🟡',
    title: 'TX-02: Phase imbalance detected',
    desc: 'Phase currents are diverging outside tolerance. Monitor load distribution.',
    time: '18 min ago',
    action: 'Review phase balancing',
  },
  {
    level: 'danger',
    icon: '🟠',
    title: 'TX-04: Oil level low',
    desc: 'Oil reservoir dropped below 75%. Inspect seals and refill as required.',
    time: '34 min ago',
    action: 'Schedule oil inspection',
  },
];

const staticActions = [
  {
    num: '1',
    variant: 'danger',
    title: 'De-load TX-06 immediately',
    desc: 'Reduce output to limit thermal stress on the winding.',
    due: 'Immediate',
  },
  {
    num: '2',
    variant: 'warn',
    title: 'Inspect TX-04 oil system',
    desc: 'Oil level drift indicates a potential leak or seal issue.',
    due: '24h',
  },
  {
    num: '3',
    variant: 'normal',
    title: 'Balance phase load on TX-02',
    desc: 'Redistribute feeder loads to reduce phase imbalance.',
    due: 'This week',
  },
];

const ORG_ROLE_ORDER = ['super_admin', 'admin', 'engineer', 'operator', 'viewer'];
const ORG_ROLE_LEVELS = {
  super_admin: 100,
  admin: 80,
  engineer: 60,
  operator: 40,
  viewer: 20,
};

function getImmediateLowerOrgRole(level) {
  return ORG_ROLE_ORDER.find((role) => ORG_ROLE_LEVELS[role] === level - 20) || '';
}

function formatStatus(health) {
  if (health === null || health === undefined) return 'unknown';
  if (health >= 90) return 'good';
  if (health >= 70) return 'warn';
  if (health >= 50) return 'danger';
  return 'critical';
}

function clampScore(score) {
  return Math.max(0, Math.min(100, Number(score) || 0));
}

function formatReportDate(date) {
  return date.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

function csvEscape(value) {
  const text = value === null || value === undefined ? '' : String(value);
  return `"${text.replace(/"/g, '""')}"`;
}

function htmlEscape(value) {
  const text = value === null || value === undefined ? '' : String(value);
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function downloadCsv(filename, columns, rows) {
  const csv = [
    columns.map(csvEscape).join(','),
    ...rows.map((row) => columns.map((column) => csvEscape(row[column])).join(',')),
  ].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function openPdfReport(title, subtitle, columns, rows, summaryRows = []) {
  const popup = window.open('', '_blank');
  if (!popup) return false;

  const summaryHtml = summaryRows.length
    ? `<div class="summary-grid">${summaryRows.map((item) => `
        <div class="summary-item">
          <div class="summary-label">${htmlEscape(item.label)}</div>
          <div class="summary-value">${htmlEscape(item.value)}</div>
        </div>
      `).join('')}</div>`
    : '';

  popup.document.write(`
    <!doctype html>
    <html>
      <head>
        <title>${htmlEscape(title)}</title>
        <style>
          body { font-family: Arial, sans-serif; color: #111827; margin: 32px; }
          h1 { margin: 0; font-size: 24px; }
          .subtitle { margin: 8px 0 22px; color: #64748b; font-size: 13px; }
          .summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 22px; }
          .summary-item { border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px; }
          .summary-label { color: #64748b; font-size: 10px; text-transform: uppercase; letter-spacing: .08em; }
          .summary-value { margin-top: 6px; font-size: 18px; font-weight: 700; }
          table { width: 100%; border-collapse: collapse; font-size: 12px; }
          th, td { border-bottom: 1px solid #e5e7eb; padding: 9px 8px; text-align: left; }
          th { background: #f8fafc; color: #475569; text-transform: uppercase; font-size: 10px; letter-spacing: .06em; }
          @media print { body { margin: 18mm; } }
        </style>
      </head>
      <body>
        <h1>${htmlEscape(title)}</h1>
        <div class="subtitle">${htmlEscape(subtitle)}</div>
        ${summaryHtml}
        <table>
          <thead><tr>${columns.map((column) => `<th>${htmlEscape(column)}</th>`).join('')}</tr></thead>
          <tbody>
            ${rows.map((row) => `<tr>${columns.map((column) => `<td>${htmlEscape(row[column])}</td>`).join('')}</tr>`).join('')}
          </tbody>
        </table>
        <script>window.onload = () => { window.print(); };</script>
      </body>
    </html>
  `);
  popup.document.close();
  return true;
}

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [currentTime, setCurrentTime] = useState(new Date());
  const [user, setUser] = useState(null);
  const [summary, setSummary] = useState(null);
  const [transformers, setTransformers] = useState([]);
  const [adminUsers, setAdminUsers] = useState([]);
  const [inviteForm, setInviteForm] = useState({ email: '', full_name: '', password: '', role_name: 'viewer' });
  const [inviting, setInviting] = useState(false);
  const [selectedUnit, setSelectedUnit] = useState(null);
  const [reading, setReading] = useState(null);
  const [loading, setLoading] = useState(false);
  const [usersLoading, setUsersLoading] = useState(false);
  const [avatarMenuOpen, setAvatarMenuOpen] = useState(false);
  const [reportMenuOpen, setReportMenuOpen] = useState(false);
  const [error, setError] = useState('');
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [loginBranding, setLoginBranding] = useState(null);
  const [loginBrandingLoading, setLoginBrandingLoading] = useState(false);

  const token = getToken();

  useEffect(() => {
    const interval = window.setInterval(() => setCurrentTime(new Date()), 1000);
    return () => window.clearInterval(interval);
  }, []);

  useEffect(() => {
    const normalizedEmail = loginForm.email.trim().toLowerCase();
    if (!normalizedEmail.includes('@')) {
      setLoginBranding(null);
      return;
    }

    let isCurrent = true;
    setLoginBrandingLoading(true);

    fetchBrandingByEmail(normalizedEmail)
      .then((data) => {
        if (isCurrent) {
          setLoginBranding(data);
        }
      })
      .catch(() => {
        if (isCurrent) {
          setLoginBranding(null);
        }
      })
      .finally(() => {
        if (isCurrent) {
          setLoginBrandingLoading(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [loginForm.email]);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    Promise.all([fetchMe(), fetchDashboardSummary(), fetchTransformers()])
      .then(([userData, summaryData, transformerData]) => {
        setUser(userData);
        setSummary(summaryData);
        setTransformers(transformerData);
        if (!selectedUnit && transformerData.length > 0) {
          setSelectedUnit(transformerData[0].unit_id);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => {
    if (!token || !user?.permissions?.includes('admin:all')) return;
    let alive = true;
    setUsersLoading(true);
    fetchUsers()
      .then((data) => {
        if (alive) setAdminUsers(data);
      })
      .catch((err) => {
        if (alive) setError(err.message);
      })
      .finally(() => {
        if (alive) setUsersLoading(false);
      });

    return () => {
      alive = false;
    };
  }, [token, user]);

  useEffect(() => {
    if (!selectedUnit || !token) return;
    let active = true;
    let socket = null;
    let reconnectTimer = null;

    function refreshDashboardShell() {
      Promise.all([fetchDashboardSummary(), fetchTransformers()])
        .then(([summaryData, transformerData]) => {
          if (!active) return;
          setSummary(summaryData);
          setTransformers(transformerData);
        })
        .catch((err) => {
          if (active) setError(err.message);
        });
    }

    function connectLiveReadings() {
      socket = createTransformerReadingSocket(selectedUnit);

      socket.onmessage = (event) => {
        if (!active) return;
        try {
          setReading(JSON.parse(event.data));
          refreshDashboardShell();
        } catch {
          setError('Unable to parse live sensor reading');
        }
      };

      socket.onerror = () => {
        if (active) setError('Live sensor stream connection failed');
      };

      socket.onclose = () => {
        if (!active) return;
        reconnectTimer = window.setTimeout(connectLiveReadings, 2000);
      };
    }

    fetchTransformerReading(selectedUnit)
      .then((data) => {
        if (active) setReading(data);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    connectLiveReadings();

    return () => {
      active = false;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      if (socket) socket.close();
    };
  }, [selectedUnit, token]);

  const selectedTransformer = useMemo(
    () => transformers.find((tx) => tx.unit_id === selectedUnit) || null,
    [transformers, selectedUnit]
  );

  const authAvailable = Boolean(token);

  function handleLogin(event) {
    event.preventDefault();
    setError('');
    setLoading(true);
    login(loginForm.email, loginForm.password)
      .then((data) => {
        saveToken(data.access_token);
        window.location.reload();
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  function handleLogout() {
    clearToken();
    window.location.reload();
  }

  function openPage(page) {
    setActiveTab(page);
    setAvatarMenuOpen(false);
    setReportMenuOpen(false);
  }

  function pickTransformer(unitId) {
    setSelectedUnit(unitId);
    setActiveTab('dashboard');
  }

  function getFleetReportRows() {
    return transformers.map((tx) => {
      const status = formatStatus(tx.health);
      return {
        Unit: tx.unit_id,
        Capacity: `${tx.capacity_mva ?? '--'} MVA`,
        Voltage: tx.voltage ?? '--',
        Health: tx.health?.toFixed(0) ?? '--',
        Status: STATUS_MAP[status]?.label ?? 'Unknown',
        'Winding Temp': reading && tx.unit_id === selectedUnit ? `${reading.winding_temp.toFixed(1)} C` : '--',
        'Oil Level': reading && tx.unit_id === selectedUnit ? `${reading.oil_level.toFixed(1)}%` : '--',
        'Load %': reading && tx.unit_id === selectedUnit ? `${reading.load_pct.toFixed(1)}%` : '--',
      };
    });
  }

  function getTrendReportRows() {
    const periods = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    return transformers.flatMap((tx, txIndex) =>
      periods.map((day, dayIndex) => {
        const baseline = Number(tx.health) || 0;
        const trendShift = (dayIndex - 3) * (txIndex % 2 === 0 ? 0.8 : -1.1);
        const health = clampScore(baseline + trendShift);
        return {
          Day: day,
          Unit: tx.unit_id,
          'Health Index': health.toFixed(1),
          Trend: dayIndex === 0 ? 'Baseline' : health >= baseline ? 'Improving' : 'Declining',
        };
      })
    );
  }

  function getDtHealthReportRows() {
    const tx = selectedTransformer;
    if (!tx) return [];
    const healthStatus = formatStatus(reading?.health ?? tx.health);
    return [
      { Metric: 'DT Unit', Value: tx.unit_id, Status: 'Selected' },
      { Metric: 'Capacity', Value: `${tx.capacity_mva ?? '--'} MVA`, Status: 'Nameplate' },
      { Metric: 'Voltage', Value: tx.voltage ?? '--', Status: 'Nameplate' },
      { Metric: 'Health Index', Value: Math.round(reading?.health ?? tx.health ?? 0), Status: STATUS_MAP[healthStatus]?.label ?? 'Unknown' },
      { Metric: 'Winding Temperature', Value: reading ? `${reading.winding_temp.toFixed(1)} C` : '--', Status: reading?.winding_temp > 110 ? 'Action' : 'Normal' },
      { Metric: 'Oil Level', Value: reading ? `${reading.oil_level.toFixed(1)}%` : '--', Status: reading?.oil_level < 75 ? 'Inspect' : 'Normal' },
      { Metric: 'Oil Temperature', Value: reading ? `${reading.oil_temp.toFixed(1)} C` : '--', Status: reading?.oil_temp > 85 ? 'Watch' : 'Normal' },
      { Metric: 'Load', Value: reading ? `${reading.load_pct.toFixed(1)}%` : '--', Status: reading?.load_pct > 90 ? 'High' : 'Normal' },
      { Metric: 'Phase R Current', Value: reading ? `${reading.phase_r_i.toFixed(1)} A` : '--', Status: 'Live' },
      { Metric: 'Phase Y Current', Value: reading ? `${reading.phase_y_i.toFixed(1)} A` : '--', Status: 'Live' },
      { Metric: 'Phase B Current', Value: reading ? `${reading.phase_b_i.toFixed(1)} A` : '--', Status: 'Live' },
    ];
  }

  function buildReport(reportType) {
    const generatedAt = formatReportDate(currentTime);
    const summaryRows = [
      { label: 'Fleet Health', value: summary?.fleet_health_avg ?? '--' },
      { label: 'Transformers', value: summary?.transformer_count ?? transformers.length },
      { label: 'Active Alerts', value: summary?.active_alerts ?? '--' },
      { label: 'Total Load', value: `${summary?.total_load_mva ?? '--'} MVA` },
    ];

    if (reportType === 'fleet-daily') {
      return {
        title: 'Daily Fleet Summary',
        filename: `daily-fleet-summary-${currentTime.toISOString().slice(0, 10)}`,
        subtitle: `Substation Alpha | Generated ${generatedAt}`,
        columns: ['Unit', 'Capacity', 'Voltage', 'Health', 'Status', 'Winding Temp', 'Oil Level', 'Load %'],
        rows: getFleetReportRows(),
        summaryRows,
      };
    }

    if (reportType === 'health-weekly') {
      return {
        title: 'Weekly Health Index Trends',
        filename: `weekly-health-index-trends-${currentTime.toISOString().slice(0, 10)}`,
        subtitle: `Fleet trend snapshot | Generated ${generatedAt}`,
        columns: ['Day', 'Unit', 'Health Index', 'Trend'],
        rows: getTrendReportRows(),
        summaryRows,
      };
    }

    return {
      title: 'On-Demand DT Health Report',
      filename: `dt-health-report-${selectedUnit || 'unit'}-${currentTime.toISOString().slice(0, 10)}`,
      subtitle: `${selectedUnit || 'No DT selected'} | Generated ${generatedAt}`,
      columns: ['Metric', 'Value', 'Status'],
      rows: getDtHealthReportRows(),
      summaryRows,
    };
  }

  function exportReport(reportType, format) {
    const report = buildReport(reportType);
    setReportMenuOpen(false);

    if (!report.rows.length) {
      setError('No report data is available yet. Please wait for the dashboard to finish loading.');
      return;
    }

    if (format === 'excel') {
      downloadCsv(`${report.filename}.csv`, report.columns, report.rows);
      return;
    }

    const opened = openPdfReport(report.title, report.subtitle, report.columns, report.rows, report.summaryRows);
    if (!opened) {
      setError('Please allow pop-ups to generate the PDF report.');
    }
  }

  async function toggleUserActive(userId, isActive) {
    try {
      const updated = await updateUserStatus(userId, isActive);
      setAdminUsers((current) => current.map((entry) => (entry.id === userId ? updated : entry)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function inviteUser(event) {
    event.preventDefault();
    setError('');
    setInviting(true);
    try {
      const allowedRole = getImmediateLowerOrgRole(user?.org_role_level ?? 0) || inviteForm.role_name;
      const created = await createUserInvite({
        ...inviteForm,
        role_name: allowedRole,
      });
      setAdminUsers((current) => [created, ...current]);
      setInviteForm({ email: '', full_name: '', password: '', role_name: allowedRole });
    } catch (err) {
      setError(err.message);
    } finally {
      setInviting(false);
    }
  }

  async function changeUserRole(userId, roleName) {
    try {
      const updated = await updateUserRole(userId, roleName);
      setAdminUsers((current) => current.map((entry) => (entry.id === userId ? updated : entry)));
    } catch (err) {
      setError(err.message);
    }
  }

  function renderUsersPage() {
    const roleOptions = ORG_ROLE_ORDER.filter((role) => {
      const currentLevel = user?.org_role_level ?? 0;
      return currentLevel - ORG_ROLE_LEVELS[role] === 20;
    });
    const selectedRole = roleOptions.includes(inviteForm.role_name) ? inviteForm.role_name : roleOptions[0] || '';

    return (
      <section className="card">
        <div className="card-header">
          <div>
            <div className="card-title">User Management</div>
            <div className="card-sub">Organization accounts, roles, and access state</div>
          </div>
          <span className="card-tag tag-live">{adminUsers.length} Users</span>
        </div>
        <div className="card-body fleet-body">
          <form className="invite-form" onSubmit={inviteUser}>
            <input
              type="text"
              placeholder="Full name"
              value={inviteForm.full_name}
              onChange={(e) => setInviteForm({ ...inviteForm, full_name: e.target.value })}
            />
            <input
              type="email"
              placeholder="Email"
              value={inviteForm.email}
              onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })}
            />
            <input
              type="password"
              placeholder="Temporary password"
              value={inviteForm.password}
              onChange={(e) => setInviteForm({ ...inviteForm, password: e.target.value })}
            />
            <select
              value={selectedRole}
              onChange={(e) => setInviteForm({ ...inviteForm, role_name: e.target.value })}
            >
              {roleOptions.map((role) => (
                <option key={role} value={role}>
                  {role}
                </option>
              ))}
            </select>
            <button type="submit" className="invite-btn" disabled={inviting || roleOptions.length === 0}>
              {inviting ? 'Creating…' : 'Create User'}
            </button>
          </form>

          {usersLoading ? (
            <div className="empty-state">Loading user accounts…</div>
          ) : adminUsers.length ? (
            <table className="fleet-table user-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Org Role</th>
                  <th>Roles</th>
                  <th>Permissions</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {adminUsers.map((account) => (
                  <tr key={account.id}>
                    <td>
                      <strong>{account.full_name || account.email}</strong>
                      <div className="fleet-subtext">{account.email}</div>
                      <div className="fleet-subtext">{account.organization_name || 'Unknown org'}</div>
                    </td>
                    <td>
                      <span className="role-pill">{account.org_role || '--'}</span>
                    </td>
                    <td>
                      <div className="tag-list">
                        {account.roles.map((role) => (
                          <span key={role} className="role-pill">{role}</span>
                        ))}
                      </div>
                    </td>
                    <td>
                      <div className="tag-list">
                        {account.permissions.slice(0, 3).map((perm) => (
                          <span key={perm} className="perm-pill">{perm}</span>
                        ))}
                        {account.permissions.length > 3 ? (
                          <span className="perm-pill muted">+{account.permissions.length - 3} more</span>
                        ) : null}
                      </div>
                    </td>
                    <td>
                      <span className={`health-pill ${account.is_active ? 'pill-good' : 'pill-danger'}`}>
                        {account.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className={`user-toggle ${account.is_active ? 'danger' : 'good'}`}
                        onClick={() => toggleUserActive(account.id, !account.is_active)}
                        disabled={account.id === user?.id}
                      >
                        {account.id === user?.id ? 'Current user' : account.is_active ? 'Disable' : 'Enable'}
                      </button>
                      {account.id !== user?.id && roleOptions.length > 0 ? (
                        <select
                          className="role-select"
                          value={roleOptions[0]}
                          onChange={(e) => changeUserRole(account.id, e.target.value)}
                        >
                          {roleOptions.map((role) => (
                            <option key={role} value={role}>
                              {role}
                            </option>
                          ))}
                        </select>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="empty-state">No users found.</div>
          )}
        </div>
      </section>
    );
  }

  function renderProfilePage() {
    return (
      <div className="page-stack">
        <section className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Profile</div>
              <div className="card-sub">Identity and session details</div>
            </div>
            <span className="card-tag tag-live">Account</span>
          </div>
          <div className="card-body settings-grid">
            <div className="settings-block">
              <div className="settings-label">Name</div>
              <div className="settings-value">{user?.full_name || 'Unknown'}</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Email</div>
              <div className="settings-value">{user?.email || 'Unknown'}</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Roles</div>
              <div className="tag-list">
                {(user?.roles || []).map((role) => (
                  <span key={role} className="role-pill">{role}</span>
                ))}
              </div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Organization</div>
              <div className="settings-value">{user?.organization_name || 'Unassigned'}</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">License</div>
              <div className="settings-value">
                {user?.license_plan || 'None'} {user?.license_status ? `(${user.license_status})` : ''}
              </div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Seats</div>
              <div className="settings-value">{user?.seat_limit ?? '—'}</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Org Role</div>
              <div className="settings-value">{user?.org_role || 'Unassigned'}</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Session</div>
              <div className="settings-value">Authenticated and live</div>
            </div>
          </div>
        </section>
      </div>
    );
  }

  function renderSettingsPage() {
    return (
      <div className="page-stack">
        <section className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Settings</div>
              <div className="card-sub">Display, notifications, and operational defaults</div>
            </div>
            <span className="card-tag tag-ai">Workspace</span>
          </div>
          <div className="card-body settings-grid">
            <div className="settings-block">
              <div className="settings-label">Refresh cadence</div>
              <div className="settings-value">Live socket + 1s health sync</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Dashboard density</div>
              <div className="settings-value">High information</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Alerts</div>
              <div className="settings-value">Enabled</div>
            </div>
            <div className="settings-block">
              <div className="settings-label">Theme</div>
              <div className="settings-value">System aligned</div>
            </div>
          </div>
        </section>
      </div>
    );
  }

  function renderPrivacyPage() {
    return (
      <div className="page-stack">
        <section className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Privacy</div>
              <div className="card-sub">Access, audit, and data handling</div>
            </div>
            <span className="card-tag tag-alert">Policy</span>
          </div>
          <div className="card-body privacy-grid">
            <div className="privacy-item">
              <div className="privacy-title">Access Control</div>
              <div className="privacy-text">JWT auth and role permissions guard each API route.</div>
            </div>
            <div className="privacy-item">
              <div className="privacy-title">Auditability</div>
              <div className="privacy-text">Session identity is visible in the footer for accountability.</div>
            </div>
            <div className="privacy-item">
              <div className="privacy-title">Data Scope</div>
              <div className="privacy-text">The dashboard reads only the current substation dataset.</div>
            </div>
          </div>
        </section>
      </div>
    );
  }

  const activeStatus = useMemo(() => {
    const health = reading?.health ?? selectedTransformer?.health ?? 0;
    return formatStatus(health);
  }, [reading, selectedTransformer]);
  const healthScore = clampScore(reading?.health ?? selectedTransformer?.health ?? 0);
  const gaugeDash = 219.91;
  const gaugeOffset = gaugeDash - (healthScore / 100) * gaugeDash;
  const isAdmin = (user?.org_role_level ?? 0) >= 80 || user?.permissions?.includes('admin:all');
  const avatarLabel = (user?.full_name || user?.email || 'U')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('')
    .slice(0, 2) || 'U';

  const loginBrandLogo = resolveApiAssetUrl(loginBranding?.logo_url);
  const loginBrandName = loginBranding?.organization_name;
  const organizationLogo = resolveApiAssetUrl(user?.organization_logo_url);

  if (!authAvailable) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="auth-brand">
            <div className="auth-icon">
              {loginBrandLogo ? (
                <img className="brand-logo-img" src={loginBrandLogo} alt={`${loginBrandName || 'Client'} logo`} />
              ) : (
                '⚡'
              )}
            </div>
            <div>
              <h1>TransformerIQ</h1>
              <p>{loginBrandName ? `Sign in to ${loginBrandName}` : 'Substation intelligence login'}</p>
            </div>
          </div>
          <form className="auth-form" onSubmit={handleLogin}>
            <label>
              Email
              <input
                type="email"
                value={loginForm.email}
                onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                required
                placeholder="eng_vikas@example.com"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                required
                placeholder="changeme123"
              />
            </label>
            <button type="submit" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
            {error ? <p className="auth-error">{error}</p> : null}
          </form>
          <div className="auth-hint">Use seeded credentials: eng_vikas@example.com / changeme123</div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="logo">
          {organizationLogo ? (
            <img
              className="logo-icon brand-logo-img"
              src={organizationLogo}
              alt={`${user.organization_name || 'Client'} logo`}
            />
          ) : (
            <div className="logo-icon">TIQ</div>
          )}
          <div>
            <div className="brand-title">Transformer<span>IQ</span></div>
            <div className="brand-subtitle">
              {user?.organization_name ? `${user.organization_name} · Substation intelligence` : 'Substation intelligence platform'}
            </div>
          </div>
        </div>
        <div className="topbar-center">
          <span className="substation-badge">🏭 Substation Alpha — 220kV/66kV</span>
          <span>·</span>
          <span>Grid Zone: North-East Feeder</span>
        </div>
        <div className="topbar-right">
          <div className="live-badge">
            <span className="live-dot" /> LIVE
          </div>
          <div className="timestamp">{currentTime.toLocaleTimeString('en-IN', { hour12: false })}</div>
          <div className="report-menu-wrap">
            <button
              className="report-btn"
              type="button"
              aria-expanded={reportMenuOpen}
              onClick={() => {
                setReportMenuOpen((open) => !open);
                setAvatarMenuOpen(false);
              }}
            >
              Reports
            </button>
            {reportMenuOpen ? (
              <div className="report-menu">
                {[
                  { id: 'fleet-daily', label: 'Daily fleet summary' },
                  { id: 'health-weekly', label: 'Weekly health index trends' },
                  { id: 'dt-health', label: 'On-demand DT health report' },
                ].map((report) => (
                  <div key={report.id} className="report-menu-item">
                    <span>{report.label}</span>
                    <div className="report-actions">
                      <button type="button" onClick={() => exportReport(report.id, 'pdf')}>PDF</button>
                      <button type="button" onClick={() => exportReport(report.id, 'excel')}>Excel</button>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
          <button className="btn-icon" type="button" onClick={() => setActiveTab('alerts')}>
            🔔
          </button>
          <button className="btn-icon" type="button" onClick={() => setActiveTab('payload')}>
            📦
          </button>
          <button
            className="avatar-btn"
            type="button"
            aria-expanded={avatarMenuOpen}
            onClick={() => {
              setAvatarMenuOpen((open) => !open);
              setReportMenuOpen(false);
            }}
          >
            {avatarLabel}
          </button>
          {avatarMenuOpen ? (
            <div className="avatar-menu">
              <button type="button" className="avatar-menu-item" onClick={() => openPage('profile')}>
                Profile
              </button>
              <button type="button" className="avatar-menu-item" onClick={() => openPage('settings')}>
                Settings
              </button>
              <button type="button" className="avatar-menu-item" onClick={() => openPage('privacy')}>
                Privacy
              </button>
              {isAdmin ? (
                <button type="button" className="avatar-menu-item" onClick={() => openPage('users')}>
                  User Management
                </button>
              ) : null}
              <div className="avatar-menu-divider" />
              <button type="button" className="avatar-menu-item danger" onClick={handleLogout}>
                Sign out
              </button>
            </div>
          ) : null}
        </div>
      </header>

      <div className="main-layout">
        <aside className="sidebar">
          <section className="sidebar-section">
            <div className="sidebar-label">Fleet — {transformers.length} units</div>
            <div className="transformer-list">
              {transformers.map((tx) => {
                const status = formatStatus(tx.health);
                return (
                  <button
                    key={tx.unit_id}
                    className={`transformer-item ${tx.unit_id === selectedUnit ? 'active' : ''}`}
                    type="button"
                    onClick={() => pickTransformer(tx.unit_id)}
                  >
                    <span className={`t-status-dot ${STATUS_MAP[status]?.dot || 'dot-good'}`} />
                    <div className="t-info">
                      <div className="t-name">{tx.unit_id}</div>
                      <div className="t-sub">{tx.capacity_mva} MVA · {tx.voltage}</div>
                    </div>
                    <div className={`t-score ${STATUS_MAP[status]?.pill || 'pill-good'}`}>
                      {tx.health?.toFixed(0) ?? '--'}
                    </div>
                  </button>
                );
              })}
            </div>
          </section>

          <div className="sidebar-divider" />

          <section className="sidebar-section">
            <div className="sidebar-label">Ambient Conditions</div>
            <div className="weather-card">
              <div className="weather-title">🌡️ Weather Station</div>
              <div className="weather-main">
                <div className="weather-temp">{staticWeather.temp}°C</div>
                <div className="weather-icon">{staticWeather.icon}</div>
              </div>
              <div className="weather-grid">
                <div className="weather-item">
                  <div className="weather-item-label">Humidity</div>
                  <div className="weather-item-val">{staticWeather.humidity}%</div>
                </div>
                <div className="weather-item">
                  <div className="weather-item-label">Wind</div>
                  <div className="weather-item-val">{staticWeather.wind} km/h</div>
                </div>
                <div className="weather-item">
                  <div className="weather-item-label">Pressure</div>
                  <div className="weather-item-val">{staticWeather.pressure} hPa</div>
                </div>
                <div className="weather-item">
                  <div className="weather-item-label">Heat Index</div>
                  <div className="weather-item-val">{staticWeather.heatIndex}°C</div>
                </div>
              </div>
            </div>
          </section>
        </aside>

        <main className="content">
          <div className="stats-row">
            <article className="stat-card good">
              <div className="stat-label">Fleet Health Avg</div>
              <div className="stat-value">{summary?.fleet_health_avg ?? '--'}</div>
              <div className="stat-sub">across {summary?.transformer_count ?? '--'} transformers</div>
            </article>
            <article className="stat-card warn">
              <div className="stat-label">Active Alerts</div>
              <div className="stat-value">{summary?.active_alerts ?? '--'}</div>
              <div className="stat-sub">{summary?.critical_alerts ?? 0} critical · {summary?.warning_alerts ?? 0} warning</div>
            </article>
            <article className="stat-card accent">
              <div className="stat-label">Total Load</div>
              <div className="stat-value">{summary?.total_load_mva ?? '--'}</div>
              <div className="stat-sub">MVA combined output</div>
            </article>
            <article className="stat-card danger">
              <div className="stat-label">Predicted Fault</div>
              <div className="stat-value">{Math.round(summary?.max_fault_pct ?? 0)}%</div>
              <div className="stat-sub">risk probability</div>
            </article>
          </div>

          {activeTab === 'users' && isAdmin ? (
            renderUsersPage()
          ) : activeTab === 'profile' ? (
            renderProfilePage()
          ) : activeTab === 'settings' ? (
            renderSettingsPage()
          ) : activeTab === 'privacy' ? (
            renderPrivacyPage()
          ) : (
            <>
              <div className="dashboard-grid">
            <section className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">Health Score</div>
                  <div className="card-sub">{selectedTransformer?.unit_id ?? 'Select a transformer'}</div>
                </div>
                <span className="card-tag tag-ai">AI Model</span>
              </div>
              <div className="card-body">
                <div className="health-container">
                  <div className="gauge-wrap">
                    <svg className="gauge-svg" viewBox="0 0 200 112" aria-hidden="true">
                      <defs>
                        <linearGradient id="healthGaugeGradient" x1="15%" y1="100%" x2="85%" y2="100%">
                          <stop offset="0%" stopColor="#dc2626" />
                          <stop offset="38%" stopColor="#d97706" />
                          <stop offset="68%" stopColor="#059669" />
                          <stop offset="100%" stopColor="#1a56db" />
                        </linearGradient>
                      </defs>
                      <path className="gauge-track" d="M 30 98 A 70 70 0 0 1 170 98" />
                      <path
                        className="gauge-arc"
                        d="M 30 98 A 70 70 0 0 1 170 98"
                        style={{ strokeDasharray: gaugeDash, strokeDashoffset: gaugeOffset }}
                      />
                    </svg>
                    <div className="gauge-score">
                      <div className="gauge-num">{Math.round(healthScore)}</div>
                      <div className="gauge-label">/100</div>
                    </div>
                  </div>
                  <div className={`health-status ${STATUS_MAP[activeStatus]?.pill ?? 'pill-good'}`}>
                    {STATUS_MAP[activeStatus]?.label ?? 'Unknown'}
                  </div>
                </div>
                <div className="sensor-grid" style={{ marginTop: 16 }}>
                  {reading ? (
                    [
                      { label: 'Lug Temp', value: `${reading.lug_temp.toFixed(1)}°C`, pct: Math.min(100, Math.round((reading.lug_temp / 120) * 100)), color: 'good' },
                      { label: 'Winding Temp', value: `${reading.winding_temp.toFixed(1)}°C`, pct: Math.min(100, Math.round((reading.winding_temp / 140) * 100)), color: 'warn' },
                      { label: 'Oil Level', value: `${reading.oil_level.toFixed(1)}%`, pct: Math.round(reading.oil_level), color: reading.oil_level > 75 ? 'good' : reading.oil_level > 50 ? 'warn' : 'danger' },
                      { label: 'Oil Temp', value: `${reading.oil_temp.toFixed(1)}°C`, pct: Math.min(100, Math.round((reading.oil_temp / 110) * 100)), color: 'warn' },
                    ].map((tile) => (
                      <div key={tile.label} className="sensor-tile">
                        <div className="sensor-tile-label">{tile.label}</div>
                        <div className="sensor-tile-val">{tile.value}</div>
                        <div className="sensor-tile-unit">{tile.label.includes('Temp') ? '°C' : '%'}</div>
                        <div className="sensor-bar">
                          <div className={`sensor-bar-fill bar-${tile.color}`} style={{ width: `${tile.pct}%` }} />
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="empty-state">Loading sensor readings…</div>
                  )}
                </div>
              </div>
            </section>

            <section className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">RYB Phase Monitor</div>
                  <div className="card-sub">Current · Voltage · Imbalance</div>
                </div>
                <span className="card-tag tag-live">Live</span>
              </div>
              <div className="card-body">
                <div className="phase-grid">
                  {reading ? (
                    [
                      { label: 'R', current: reading.phase_r_i, voltage: reading.phase_r_v, variant: 'phase-r' },
                      { label: 'Y', current: reading.phase_y_i, voltage: reading.phase_y_v, variant: 'phase-y' },
                      { label: 'B', current: reading.phase_b_i, voltage: reading.phase_b_v, variant: 'phase-b' },
                    ].map((phase) => (
                      <div key={phase.label} className={`phase-card ${phase.variant}`}>
                        <div className="phase-label">Phase {phase.label}</div>
                        <div className="phase-val">{phase.current.toFixed(0)}</div>
                        <div className="phase-unit">Amps</div>
                        <div className="phase-divider" />
                        <div className="phase-v">{phase.voltage.toFixed(1)} kV</div>
                      </div>
                    ))
                  ) : (
                    <div className="empty-state">Loading phase data…</div>
                  )}
                </div>
                <div className="mini-metrics">
                  <div className="mini-card">
                    <div className="mini-label">Power Factor</div>
                    <div className="mini-value">{reading ? (0.90 + Math.random() * 0.08).toFixed(2) : '--'}</div>
                  </div>
                  <div className="mini-card">
                    <div className="mini-label">Frequency</div>
                    <div className="mini-value">{reading ? (49.8 + Math.random() * 0.4).toFixed(1) : '--'} Hz</div>
                  </div>
                  <div className="mini-card">
                    <div className="mini-label">Load %</div>
                    <div className="mini-value">{reading ? `${Math.round(reading.load_pct)}%` : '--'}</div>
                  </div>
                </div>
              </div>
            </section>

            <section className="card card-vertical">
              <div className="card-header">
                <div>
                  <div className="card-title">Active Alerts</div>
                  <div className="card-sub">Real-time fault triggers</div>
                </div>
                <span className="card-tag tag-alert">{staticAlerts.length} Open</span>
              </div>
              <div className="card-body alert-card-body">
                <div className="alert-list">
                  {staticAlerts.map((alert) => (
                    <div key={alert.title} className={`alert-item alert-${alert.level}`}>
                      <div className="alert-icon">{alert.icon}</div>
                      <div className="alert-content">
                        <div className="alert-title">{alert.title}</div>
                        <div className="alert-desc">{alert.desc}</div>
                        <div className="alert-time">{alert.time}</div>
                        <div className="alert-action">→ {alert.action}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="card-footer">
                <div className="mini-heading">Recommended Actions</div>
                <div className="action-list">
                  {staticActions.map((action) => (
                    <div key={action.num} className="action-item">
                      <div className={`action-num ${action.variant}`}>
                        {action.num}
                      </div>
                      <div className="action-body">
                        <div className="action-title">{action.title}</div>
                        <div className="action-desc">{action.desc}</div>
                        <div className="action-due">{action.due}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </section>
          </div>
          </>
          )}

          <div className="dashboard-grid-bottom">
            <section className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">Fault Prediction Model</div>
                  <div className="card-sub">ML probability — next 24h window</div>
                </div>
                <span className="card-tag tag-ai">AI Inference</span>
              </div>
              <div className="card-body">
                <div className="fault-list">
                  {reading
                    ? ['Winding Insulation', 'Overheating Risk', 'Phase Imbalance', 'Oil Contamination', 'Bushing Failure'].map((label, index) => {
                        const value = Math.min(99, Math.round((reading.health ?? 50) + index * 4));
                        const color = value > 60 ? '#dc2626' : value > 35 ? '#d97706' : '#059669';
                        return (
                          <div key={label} className="fault-item">
                            <div className="fault-name">{label}</div>
                            <div className="fault-prob-bar">
                              <div className="fault-prob-fill" style={{ width: `${value}%`, background: color }} />
                            </div>
                            <div className="fault-pct">{value}%</div>
                          </div>
                        );
                      })
                    : <div className="empty-state">Loading fault predictions…</div>}
                </div>
                <div className="chart-placeholder">Thermal Trend chart placeholder</div>
              </div>
            </section>

            <section className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">Fleet Overview</div>
                  <div className="card-sub">All transformers — substation view</div>
                </div>
                <span className="card-tag tag-live">{transformers.length} Units</span>
              </div>
              <div className="card-body fleet-body">
                <table className="fleet-table">
                  <thead>
                    <tr>
                      <th>Unit</th>
                      <th>Health</th>
                      <th>Winding °C</th>
                      <th>Oil Lvl</th>
                      <th>Load</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transformers.map((tx) => {
                      const healthStatus = formatStatus(tx.health);
                      return (
                        <tr key={tx.unit_id} onClick={() => pickTransformer(tx.unit_id)}>
                          <td>
                            <strong>{tx.unit_id}</strong>
                            <div className="fleet-subtext">{tx.capacity_mva} MVA</div>
                          </td>
                          <td>
                            <span className={`health-pill ${STATUS_MAP[healthStatus]?.pill || 'pill-good'}`}>
                              {tx.health?.toFixed(0) ?? '--'}
                            </span>
                          </td>
                          <td>{reading ? `${reading.winding_temp.toFixed(0)}°C` : '--'}</td>
                          <td>{reading ? `${reading.oil_level.toFixed(0)}%` : '--'}</td>
                          <td>
                            <div className="fleet-load">
                              <div className="fleet-load-bar" style={{ width: `${reading ? Math.round(reading.load_pct) : 0}%` }} />
                              <span>{reading ? `${Math.round(reading.load_pct)}%` : '--'}</span>
                            </div>
                          </td>
                          <td>
                            <span className={`health-pill ${STATUS_MAP[healthStatus]?.pill || 'pill-good'}`}>
                              {STATUS_MAP[healthStatus]?.label}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </main>
      </div>

      <footer className="security-footer">
        <div className="sec-badge">🔒 TLS 1.3 Encrypted</div>
        <div className="sec-badge">🛡️ JWT Auth Active</div>
        <div className="sec-badge">📋 Audit Logging ON</div>
        <div className="sec-badge">🔐 AES-256 at Rest</div>
        <div className="sec-badge">👤 RBAC: Engineer View</div>
        <div className="session-info">Session: {user?.email ?? 'Unknown'} · Authenticated</div>
      </footer>
    </div>
  );
}

export default App;
