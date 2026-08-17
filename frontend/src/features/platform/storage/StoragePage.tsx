import React from "react";

interface StoragePageProps {
  storage: any;
}

export function StoragePage({ storage }: StoragePageProps) {
  if (!storage) return null;
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-bold text-white">System Storage Breakdown</h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">PostgreSQL Database</span>
          <span className="text-xl font-bold text-white">{storage.postgresql_db_size}</span>
        </div>
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">MongoDB Datastore</span>
          <span className="text-xl font-bold text-white">{storage.mongodb_db_size}</span>
        </div>
        <div className="bg-[#0F172A] p-5 rounded-xl border border-slate-800">
          <span className="text-slate-400 block mb-1">Media Assets Storage</span>
          <span className="text-xl font-bold text-white">{storage.media_assets_size}</span>
        </div>
      </div>
    </div>
  );
}
