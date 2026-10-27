import React, { useEffect, useState } from 'react';
import { Server, ShieldAlert, CheckCircle, Clock, Activity, LayoutDashboard, FileTerminal, ArrowRightLeft, Loader2, AlertTriangle, Network, RefreshCw } from 'lucide-react';

// Misma origen: nginx (lab) o el proxy de Vite reenvían /api a la API.
const API_BASE = '';
// El cron del lab escribe extracts cada 5 min; el UI reconsulta la API sin
// esperar un clic en «Actualizar» (misma idea que topologia.html).
const AUTO_REFRESH_MS = 30_000;

const STATUS_META = {
  drift: { icon: ShieldAlert, colorClass: 'text-rose-400', badgeIcon: ShieldAlert, badgeIconClass: 'text-rose-500' },
  sync: { icon: CheckCircle, colorClass: 'text-emerald-400', badgeIcon: CheckCircle, badgeIconClass: 'text-emerald-500' },
  'no-data': { icon: Clock, colorClass: 'text-slate-500', badgeIcon: Clock, badgeIconClass: 'text-slate-500' },
};

function useDevices(reloadToken) {
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setRefreshing(true);
    fetch(`${API_BASE}/api/devices`, { cache: 'no-store' })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (!cancelled) {
          setDevices(data);
          setError(null);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
          setRefreshing(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [reloadToken]);

  return { devices, loading, refreshing, error };
}

function useDeviceDetail(deviceId, reloadToken) {
  const [device, setDevice] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!deviceId) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetch(`${API_BASE}/api/devices/${deviceId}`, { cache: 'no-store' })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (!cancelled) setDevice(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [deviceId, reloadToken]);

  return { device, loading, error };
}

function ApiErrorScreen({ message }) {
  return (
    <div className="flex h-screen items-center justify-center bg-slate-900 text-slate-300">
      <div className="max-w-md text-center">
        <AlertTriangle size={48} className="mx-auto mb-4 text-amber-500" />
        <h1 className="text-lg font-semibold text-white mb-2">No se pudo conectar con la API</h1>
        <p className="text-sm text-slate-400">
          No hay respuesta de <code className="bg-slate-800 px-1 rounded">/api</code> en
          este mismo sitio. En el lab, nginx debe estar sirviendo el dashboard.
          En desarrollo local, Vite reenvía <code className="bg-slate-800 px-1 rounded">/api</code> a
          <code className="bg-slate-800 px-1 rounded">127.0.0.1:8000</code>.
        </p>
        <p className="mt-3 text-xs text-slate-500">{message}</p>
      </div>
    </div>
  );
}

export default function App() {
  const [reloadToken, setReloadToken] = useState(0);
  const { devices, loading: loadingDevices, refreshing, error: devicesError } = useDevices(reloadToken);
  const [selectedId, setSelectedId] = useState(null);
  const refresh = () => setReloadToken((token) => token + 1);

  useEffect(() => {
    const timer = setInterval(() => {
      setReloadToken((token) => token + 1);
    }, AUTO_REFRESH_MS);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!selectedId && devices.length > 0) {
      setSelectedId(devices[0].id);
    }
  }, [devices, selectedId]);

  const { device: selectedDevice, loading: loadingDetail, error: detailError } = useDeviceDetail(selectedId, reloadToken);

  if (loadingDevices && devices.length === 0) {
    return (
      <div className="flex h-screen items-center justify-center bg-slate-900 text-slate-400">
        <Loader2 size={28} className="animate-spin mr-3" /> Cargando inventario de equipos…
      </div>
    );
  }

  if (devicesError && devices.length === 0) {
    return <ApiErrorScreen message={devicesError} />;
  }

  const stats = {
    total: devices.length,
    drifted: devices.filter((d) => d.status === 'drift').length,
    sync: devices.filter((d) => d.status === 'sync').length,
  };

  return (
    <div className="flex h-screen bg-slate-900 text-slate-200 font-sans">

      {/* Sidebar - Menu Lateral */}
      <div className="w-72 bg-slate-800 border-r border-slate-700 flex flex-col">
        <div className="p-6 border-b border-slate-700">
          <div className="flex items-center gap-3 text-emerald-400 mb-2">
            <Activity size={28} />
            <h1 className="text-xl font-bold tracking-tight">NetEnforcer</h1>
          </div>
          <p className="text-xs text-slate-400">GitOps Network Governance</p>
          <button
            type="button"
            onClick={() => { window.location.href = '/topologia.html?v=5'; }}
            className="mt-4 w-full flex items-center justify-center gap-2 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-700/40 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors"
          >
            <Network size={16} />
            Ver topología
          </button>
        </div>

        <div className="p-4 flex-1 overflow-y-auto">
          <h2 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-4">Inventario de Equipos</h2>
          {devices.length === 0 ? (
            <p className="text-sm text-slate-500">
              No hay equipos con Source of Truth definida en <code className="bg-slate-900 px-1 rounded">04_Source_of_Truth/</code>.
            </p>
          ) : (
            <div className="space-y-2">
              {devices.map((device) => {
                const meta = STATUS_META[device.status] ?? STATUS_META['no-data'];
                const BadgeIcon = meta.badgeIcon;
                return (
                  <button
                    key={device.id}
                    onClick={() => setSelectedId(device.id)}
                    className={`w-full text-left p-3 rounded-lg flex items-center justify-between transition-colors ${
                      selectedId === device.id
                        ? 'bg-slate-700 shadow-md ring-1 ring-slate-600'
                        : 'hover:bg-slate-700/50'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <Server size={18} className={meta.colorClass} />
                      <div>
                        <div className="font-medium text-sm text-slate-200">{device.id}</div>
                        <div className="text-xs text-slate-400">{device.ip}</div>
                      </div>
                    </div>
                    <BadgeIcon size={16} className={meta.badgeIconClass} />
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">

        {/* Top Navbar / Stats */}
        <div className="h-20 bg-slate-800/50 border-b border-slate-700 flex items-center justify-between px-8">
          <div className="flex items-center gap-3">
            <LayoutDashboard className="text-slate-400" size={20} />
            <span className="text-slate-300 font-medium">Dashboard de Auditoría</span>
            <button
              type="button"
              onClick={refresh}
              disabled={refreshing}
              className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 disabled:opacity-60 text-slate-100 border border-slate-600 px-3 py-2 rounded-lg text-sm font-medium transition-colors"
              title={`También se actualiza solo cada ${AUTO_REFRESH_MS / 1000}s`}
            >
              <RefreshCw size={16} className={refreshing ? 'animate-spin' : ''} />
              Actualizar
            </button>
            <span className="text-xs text-slate-500">auto {AUTO_REFRESH_MS / 1000}s</span>
          </div>

          <div className="flex gap-4">
            <div className="bg-slate-800 border border-slate-700 px-4 py-2 rounded-lg flex items-center gap-3">
              <div className="text-slate-400 text-sm">Total Equipos</div>
              <div className="text-xl font-bold text-slate-100">{stats.total}</div>
            </div>
            <div className="bg-emerald-900/20 border border-emerald-800/30 px-4 py-2 rounded-lg flex items-center gap-3">
              <div className="text-emerald-400 text-sm">En Sincronía</div>
              <div className="text-xl font-bold text-emerald-400">{stats.sync}</div>
            </div>
            <div className="bg-rose-900/20 border border-rose-800/30 px-4 py-2 rounded-lg flex items-center gap-3">
              <div className="text-rose-400 text-sm">Desviados (Drift)</div>
              <div className="text-xl font-bold text-rose-400">{stats.drifted}</div>
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-y-auto p-8 bg-slate-900">

          {loadingDetail && (
            <div className="flex items-center justify-center py-24 text-slate-500">
              <Loader2 size={24} className="animate-spin mr-3" /> Cargando diff…
            </div>
          )}

          {!loadingDetail && detailError && (
            <div className="flex flex-col items-center justify-center py-24 text-slate-500">
              <AlertTriangle size={40} className="mb-3 text-amber-500" />
              <p>No se pudo cargar el detalle de {selectedId}.</p>
              <p className="text-xs mt-1">{detailError}</p>
            </div>
          )}

          {!loadingDetail && !detailError && selectedDevice && (
            <>
              {/* Device Header */}
              <div className="mb-6 flex items-start justify-between">
                <div>
                  <h2 className="text-2xl font-bold text-white flex items-center gap-3">
                    {selectedDevice.id}
                    {selectedDevice.status === 'drift' && (
                      <span className="px-3 py-1 text-xs font-semibold bg-rose-500/10 text-rose-400 rounded-full border border-rose-500/20">
                        Drift Detectado
                      </span>
                    )}
                    {selectedDevice.status === 'sync' && (
                      <span className="px-3 py-1 text-xs font-semibold bg-emerald-500/10 text-emerald-400 rounded-full border border-emerald-500/20">
                        Conforme a Git
                      </span>
                    )}
                    {selectedDevice.status === 'no-data' && (
                      <span className="px-3 py-1 text-xs font-semibold bg-slate-500/10 text-slate-400 rounded-full border border-slate-500/20">
                        Sin datos recientes
                      </span>
                    )}
                  </h2>
                  <div className="mt-2 flex gap-4 text-sm text-slate-400">
                    <span className="flex items-center gap-1"><FileTerminal size={14}/> {selectedDevice.type}</span>
                    <span>•</span>
                    <span>{selectedDevice.role}</span>
                    <span>•</span>
                    <span>Última auditoría: {selectedDevice.lastCheck ?? 'nunca'}</span>
                  </div>
                </div>

                {selectedDevice.status === 'drift' && (
                  <button className="bg-rose-600 hover:bg-rose-500 text-white px-4 py-2 rounded-lg font-medium text-sm transition-colors shadow-lg shadow-rose-900/20">
                    Auto-Remediar (Rollback)
                  </button>
                )}
              </div>

              {selectedDevice.status === 'no-data' ? (
                <div className="space-y-6">
                  <div className="bg-slate-950 rounded-xl border border-slate-700 p-12 text-center text-slate-500">
                    <Clock size={48} className="mx-auto mb-4 text-slate-600" />
                    <p>Sin extract reciente para este equipo.</p>
                    <p className="text-xs mt-2">
                      Ejecuta <code className="bg-slate-900 px-1 rounded">netenforcer extract --host {selectedDevice.id}</code> y refresca.
                    </p>
                  </div>
                  {Array.isArray(selectedDevice.sotLines) && selectedDevice.sotLines.length > 0 && (
                    <div className="bg-slate-950 rounded-xl border border-slate-700 overflow-hidden">
                      <div className="bg-slate-800 px-4 py-3 border-b border-slate-700 text-sm font-medium text-slate-300">
                        Source of Truth aprobado (Git) — aún sin extract para contrastar
                      </div>
                      <div className="p-4 font-mono text-xs leading-relaxed text-slate-300 max-h-80 overflow-auto space-y-0.5">
                        {selectedDevice.sotLines.map((line, index) => (
                          <div key={index} className="whitespace-pre-wrap">{line}</div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <>
                  {/* Diff Viewer */}
                  <div className="bg-slate-950 rounded-xl border border-slate-700 overflow-hidden shadow-2xl">
                    <div className="bg-slate-800 px-4 py-3 border-b border-slate-700 flex justify-between items-center text-sm font-medium text-slate-300">
                      <div className="flex items-center gap-2">
                        <FileTerminal size={16} /> Comparación: Source of Truth (Git) vs Estado Real
                      </div>
                      <div className="flex gap-4 text-xs">
                        <span className="flex items-center gap-1"><span className="w-3 h-3 bg-rose-900/80 border border-rose-500 rounded-sm"></span> Eliminado de Git</span>
                        <span className="flex items-center gap-1"><span className="w-3 h-3 bg-emerald-900/80 border border-emerald-500 rounded-sm"></span> Agregado Manualmente</span>
                      </div>
                    </div>

                    <div className="p-4 font-mono text-sm leading-relaxed overflow-x-auto">
                      {selectedDevice.status === 'sync' ? (
                        <div className="text-center py-12 text-slate-500 flex flex-col items-center">
                          <CheckCircle size={48} className="mb-4 text-emerald-500/50" />
                          <p>La configuración del equipo coincide perfectamente con el Source of Truth.</p>
                        </div>
                      ) : (
                        <div className="space-y-1">
                          {selectedDevice.diff.map((line, index) => {
                            let lineClass = 'text-slate-300 px-2 rounded';
                            let prefix = '  ';

                            // Toda desviación vs SoT (alta o baja) se marca en rojo.
                            if (line.type === 'added') {
                              lineClass = 'bg-rose-900/30 text-rose-300 border-l-2 border-rose-500 px-2 w-full inline-block';
                              prefix = '+ ';
                            } else if (line.type === 'removed') {
                              lineClass = 'bg-rose-900/30 text-rose-300 border-l-2 border-rose-500 px-2 w-full inline-block line-through opacity-80';
                              prefix = '- ';
                            }

                            return (
                              <div key={index} className="flex">
                                <span className="w-6 text-slate-600 select-none">{prefix}</span>
                                <span className={lineClass}>{line.text}</span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Context Note */}
                  {selectedDevice.status === 'drift' && (
                    <div className="mt-6 bg-slate-800/50 border border-slate-700 rounded-lg p-4 text-sm text-slate-300">
                      <h3 className="font-semibold text-slate-100 mb-2 flex items-center gap-2">
                        <ArrowRightLeft size={16} /> Análisis del Impacto
                      </h3>
                      <p>
                        Se detectaron {selectedDevice.diff.filter((l) => l.type !== 'unchanged').length} línea(s)
                        fuera del Source of Truth. Revisa el visor de arriba para el detalle línea por línea.
                      </p>
                    </div>
                  )}

                  {/* Baseline SoT (archivo completo o proyección meraki-&lt;serial&gt;) */}
                  {Array.isArray(selectedDevice.sotLines) && selectedDevice.sotLines.length > 0 && (
                    <div className="mt-6 bg-slate-950 rounded-xl border border-slate-700 overflow-hidden">
                      <div className="bg-slate-800 px-4 py-3 border-b border-slate-700 text-sm font-medium text-slate-300">
                        Source of Truth aprobado
                        {String(selectedDevice.id).startsWith('meraki-')
                          ? ' (proyección por equipo)'
                          : ' (Git)'}
                      </div>
                      <div className="p-4 font-mono text-xs leading-relaxed text-slate-300 max-h-80 overflow-auto space-y-0.5">
                        {selectedDevice.sotLines.map((line, index) => (
                          <div key={index} className="whitespace-pre-wrap">{line}</div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </>
          )}

        </div>
      </div>
    </div>
  );
}
