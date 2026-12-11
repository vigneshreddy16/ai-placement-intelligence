import React, { useCallback, useEffect, useState } from 'react';
import { Bell, CheckCheck, Loader2 } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/utils';
import type { NotificationItem } from '../types';
import { EmptyState } from '../components/common/EmptyState';

export const NotificationsPage: React.FC<{ refreshSignal: number }> = ({ refreshSignal }) => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [onlyUnread, setOnlyUnread] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listNotifications();
      setItems(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, refreshSignal]);

  const handleMarkRead = async (id: string) => {
    await api.markNotificationRead(id);
    await load();
  };

  const handleMarkAll = async () => {
    await api.markAllNotificationsRead();
    await load();
  };

  const visible = onlyUnread ? items.filter((i) => !i.is_read) : items;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Notification Center</h1>
          <p className="mt-1 text-sm text-slate-500">
            Deadline reminders, new opportunity alerts, and duplicate conflict notices.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setOnlyUnread(!onlyUnread)}
            className={`rounded-xl border px-3.5 py-2 text-xs font-semibold cursor-pointer ${
              onlyUnread
                ? 'border-indigo-600 bg-indigo-50 text-indigo-700'
                : 'border-slate-200 bg-white text-slate-700'
            }`}
          >
            {onlyUnread ? 'Showing Unread' : 'Filter Unread'}
          </button>
          <button
            type="button"
            onClick={handleMarkAll}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
          >
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading notifications...
        </div>
      ) : visible.length === 0 ? (
        <EmptyState
          icon={<Bell className="h-6 w-6" />}
          title="All caught up"
          description="Notifications appear here when new placements arrive or 48h/6h deadline reminders trigger."
        />
      ) : (
        <div className="space-y-3">
          {visible.map((n) => (
            <div
              key={n.id}
              className={`flex flex-wrap items-start justify-between gap-4 rounded-2xl border p-4 transition-all ${
                n.is_read ? 'border-slate-200 bg-white' : 'border-indigo-200 bg-indigo-50/40'
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  {!n.is_read && <span className="h-2 w-2 rounded-full bg-indigo-600" />}
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                    {n.channel}
                  </span>
                  <span className="text-xs text-slate-400">{formatDateTime(n.created_at)}</span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">{n.title}</h3>
                <p className="text-sm text-slate-600 whitespace-pre-line">{n.message}</p>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  onClick={() => handleMarkRead(n.id)}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
