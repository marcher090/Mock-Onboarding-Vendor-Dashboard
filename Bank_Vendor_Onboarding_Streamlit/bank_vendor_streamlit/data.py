"""Read-only SQLite access and procurement calculations; independent of Streamlit."""
from contextlib import closing
from pathlib import Path
import sqlite3
import pandas as pd

DB = Path(__file__).resolve().with_name('bank_vendor.db')
DIMENSIONS = ['compliance','operations','technology','security','commercial','implementation']
VENDORS = ['Meridian','Apex','Northstar']

def query(sql, params=()):
    with closing(sqlite3.connect(DB.resolve().as_uri()+'?mode=ro', uri=True)) as con:
        return pd.read_sql_query(sql, con, params=params)

def reference_data():
    return {name: query(f'SELECT * FROM {name}') for name in (
        'vendors','months','complexity','demand','staffing','profile','horizon','sla','weights',
        'control_assessments','complexity_assumptions','month_assumptions','scenario_presets','model_metadata','kpi_targets')}

def scenario(complexity, volume, staffing, profile, horizon, sla):
    if sla not in (2,3,5,7) or horizon not in (3,6,12):
        raise ValueError('Unsupported SLA or horizon')
    # SLA column identifiers are from a fixed whitelist, all values use bound parameters.
    sql = f'''SELECT s.vendor, s.monthno, m.month, s.received, s.capacity, s.resolved,
        s.elapsed_days, s.manual_resolved, s.exception_resolved, s.open AS backlog,
        s.approved, s.activated, s.spend, s.fixed_spend, s.ftr_ppm,
        s.ontime{sla} AS on_time, s.overdue{sla} AS overdue
        FROM simulation s JOIN months m USING(monthno)
        WHERE s.complexity=? AND s.volume=? AND s.staffing=? AND s.demand_profile=? AND s.monthno<=?
        ORDER BY s.vendor,s.monthno'''
    df = query(sql,(complexity,volume,staffing,profile,horizon))
    if len(df)!=3*horizon: raise ValueError('Scenario not found or incomplete')
    df['sla_rate'] = df.on_time / df.resolved.replace(0,float('nan'))
    df['turnaround'] = df.elapsed_days / df.resolved.replace(0,float('nan'))
    return df

def summarize(monthly, vendors, weights, defaults):
    fields=['received','capacity','resolved','elapsed_days','manual_resolved','exception_resolved','approved','activated','spend','fixed_spend','on_time']
    sums=monthly.groupby('vendor')[fields].sum()
    last=monthly.sort_values('monthno').groupby('vendor').last()[['backlog','overdue','ftr_ppm']]
    a=sums.join(last).join(vendors.set_index('vendor'))
    def div(n,d): return a[n]/a[d].replace(0,float('nan'))
    a['sla_rate']=div('on_time','resolved'); a['completion_rate']=div('resolved','received')
    a['quality']=a.ftr_ppm/1e6; a['turnaround']=div('elapsed_days','resolved')
    a['exception_rate']=div('exception_resolved','resolved'); a['utilization']=div('resolved','capacity')
    a['unit_cost']=div('spend','resolved'); a['activation_cost']=div('spend','activated'); a['variable_spend']=a.spend-a.fixed_spend
    a['operations']=100*(.5*a.sla_rate+.25*a.completion_rate+.25*a.quality)
    a['commercial']=100*a.unit_cost.min()/a.unit_cost
    raw=pd.Series(weights,dtype=float).reindex(DIMENSIONS).fillna(0)
    if raw.sum()==0: raw=pd.Series(defaults,dtype=float).reindex(DIMENSIONS)
    norm=raw/raw.sum()
    a['score']=a[DIMENSIONS].mul(norm).sum(axis=1,min_count=len(DIMENSIONS))
    a=a.reset_index().sort_values(['score','vendor'],ascending=[False,True]).set_index('vendor')
    a['rank']=range(1,len(a)+1)
    eligible=a[a.gate=='Pass']; preferred=eligible.index[0] if not eligible.empty else None
    a['status']=['Preferred bidder' if v==preferred else 'Review required' if g!='Pass' else 'Alternative' for v,g in zip(a.index,a.gate)]
    return a,norm,preferred
