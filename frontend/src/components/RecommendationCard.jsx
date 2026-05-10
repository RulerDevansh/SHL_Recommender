import React from 'react';
import { ExternalLink, CheckCircle2 } from 'lucide-react';

export default function RecommendationCard({ recommendation }) {
  return (
    <div className="bg-slate-800 p-5 rounded-2xl shadow-lg border border-slate-700 hover:border-shl-lightBlue/50 transition-all group hover:-translate-y-1">
      <div className="flex justify-between items-start mb-3">
        <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-shl-lightBlue/10 text-shl-lightBlue border border-shl-lightBlue/20">
          Type: {recommendation.test_type}
        </span>
        <a 
          href={recommendation.url} 
          target="_blank" 
          rel="noopener noreferrer"
          className="text-slate-500 hover:text-shl-lightBlue transition-colors p-1"
        >
          <ExternalLink size={18} />
        </a>
      </div>
      
      <h3 className="text-lg font-bold text-slate-100 mb-2 group-hover:text-shl-lightBlue transition-colors leading-tight">
        {recommendation.name}
      </h3>
      
      <div className="flex items-center gap-2 text-sm text-slate-400 mb-4">
        <CheckCircle2 size={16} className="text-shl-lightBlue" />
        <span className="font-medium">Validated SHL Instrument</span>
      </div>
      
      <a 
        href={recommendation.url}
        target="_blank"
        rel="noopener noreferrer"
        className="block w-full text-center py-2.5 bg-slate-700/50 hover:bg-shl-blue hover:text-white text-slate-200 font-bold rounded-xl transition-all border border-slate-600 hover:border-shl-blue"
      >
        View in Catalog
      </a>
    </div>
  );
}
