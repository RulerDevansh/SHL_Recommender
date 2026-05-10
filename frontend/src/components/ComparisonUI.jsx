import React from 'react';
import { Check } from 'lucide-react';

export default function ComparisonUI({ items }) {
  return (
    <div className="bg-slate-800 rounded-2xl shadow-xl border border-slate-700 overflow-hidden animate-fade-in">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-900/50 border-b border-slate-700">
              <th className="p-4 font-bold text-slate-400 text-xs uppercase tracking-wider">Assessment Details</th>
              {items.map((item, i) => (
                <th key={i} className="p-4 font-bold text-shl-lightBlue min-w-[160px] text-sm">
                  {item.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr className="border-b border-slate-700/50">
              <td className="p-4 text-xs font-bold text-slate-500 uppercase">Assessment Type</td>
              {items.map((item, i) => (
                <td key={i} className="p-4 text-sm text-slate-300">
                  {item.test_type === 'P' ? 'Personality' : 
                   item.test_type === 'A' ? 'Ability/Aptitude' :
                   item.test_type === 'K' ? 'Knowledge/Skills' :
                   item.test_type === 'S' ? 'Simulation' : 'Other'}
                </td>
              ))}
            </tr>
            <tr className="border-b border-slate-700/50">
              <td className="p-4 text-xs font-bold text-slate-500 uppercase">Status</td>
              {items.map((item, i) => (
                <td key={i} className="p-4 text-shl-lightBlue">
                  <div className="flex items-center gap-1">
                    <Check size={18} />
                    <span className="text-xs font-semibold">Active</span>
                  </div>
                </td>
              ))}
            </tr>
            <tr>
              <td className="p-4 text-xs font-bold text-slate-500 uppercase">Direct Access</td>
              {items.map((item, i) => (
                <td key={i} className="p-4">
                  <a 
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-block px-3 py-1 bg-slate-700 hover:bg-shl-blue text-white text-[10px] font-bold rounded-md transition-colors border border-slate-600"
                  >
                    OPEN CATALOG
                  </a>
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <div className="p-4 bg-slate-900/80 text-[10px] text-slate-500 italic border-t border-slate-700">
        * Comparison generated from live catalog data. Detailed competency mappings available upon request.
      </div>
    </div>
  );
}
