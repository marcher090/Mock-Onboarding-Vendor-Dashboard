"""GlobalBank | SQL-backed vendor procurement dashboard."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from data import reference_data, scenario, summarize, DIMENSIONS, VENDORS

st.set_page_config(page_title='GlobalBank | Vendor assessment', layout='wide', page_icon='▥')
st.markdown('''<style>
.block-container{padding-top:1.4rem;padding-bottom:2rem;max-width:1800px}
[data-testid="stSidebar"]{background:#102d4c}
[data-testid="stSidebar"] :is(h1,h2,h3,p,label,span){color:#e3edf6}
[data-testid="stSidebar"] [data-baseweb="select"] span{color:#17334e}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] a{color:#8ad5d4}
[data-testid="stMetric"]{background:white;border:1px solid #d8e2eb;border-top:3px solid #00868b;padding:.75rem .8rem;border-radius:5px}
[data-testid="stMetricValue"]{font-size:clamp(1.05rem,1.8vw,1.75rem)}
[data-testid="stMetricLabel"]{color:#526a7e}
[data-testid="stVerticalBlockBorderWrapper"]{background:white;border-radius:6px}
.panel-title{background:#143653;color:white;padding:.5rem .7rem;margin:-.15rem 0 .5rem;border-radius:3px;font-size:.94rem;font-weight:600}
.brand{font-size:1.55rem;font-weight:750;color:white;letter-spacing:.02em}.subbrand{font-size:.72rem;color:#9ec6da;letter-spacing:.15em}
h1{letter-spacing:-.045em}div[data-testid="stCaptionContainer"]{color:#607487}
</style>''', unsafe_allow_html=True)

@st.cache_data
def refs(): return reference_data()
@st.cache_data(max_entries=128)
def load(*args): return scenario(*args)

r=refs(); defaults=r['weights'].set_index('dimension').default_weight.to_dict()
labels=r['weights'].set_index('dimension').label.to_dict()
colors={'Meridian':'#163E65','Apex':'#00868B','Northstar':'#81A7AD'}
base={'complexity':'Complex','volume':18000,'staffing':100,'profile':'Seasonal','horizon':12,'sla':3,'focus':'Preferred bidder'}
for k,v in {**base,**{'w_'+k:v for k,v in defaults.items()}}.items():
    if k not in st.session_state: st.session_state[k]=v
# Keep weight widget values when navigating away from the scorecard page.
for k in DIMENSIONS:
    st.session_state['w_'+k] = st.session_state['w_'+k]

def reset():
    st.session_state.update(base); reset_weights()
def reset_weights():
    for k,v in defaults.items(): st.session_state['w_'+k]=v

def apply_preset():
    preset=r['scenario_presets'].set_index('name').loc[st.session_state.preset]
    st.session_state.update({'complexity':preset.complexity,'volume':int(preset.volume),'staffing':int(preset.staffing),'profile':preset.demand_profile,'horizon':int(preset.horizon),'sla':int(preset.sla)})

with st.sidebar:
    st.markdown('<div class="brand">▥ GlobalBank</div><div class="subbrand">PROCUREMENT INTELLIGENCE</div>',unsafe_allow_html=True)
    st.divider()
    page=st.radio('Report pages',['Vendor Assessment','Performance Simulation','Risk & Compliance','Cost Analysis','Scenarios','Weighted Scorecard','Model Assumptions'],label_visibility='collapsed',key='page')
    st.divider()
    st.caption('SIMULATION CONTROLS')
    st.selectbox('Scenario preset',r['scenario_presets'].name.tolist(),index=2,key='preset')
    st.button('Apply preset',on_click=apply_preset,use_container_width=True)
    st.button('Reset all controls',on_click=reset,use_container_width=True)
    st.caption('Fictional data • Q4 2026 evaluation')

st.title('Bank Vendor Onboarding Assessment')
st.caption(f'{page}  /  Third-party onboarding services  /  Illustrative procurement')
a,b,c,d,e,f=st.columns([1,1.3,1,1,1,1])
a.selectbox('Case complexity',r['complexity'].complexity.tolist(),key='complexity')
b.select_slider('Monthly applications',options=r['demand'].monthly_volume.tolist(),key='volume',format_func=lambda x:f'{x:,}')
c.selectbox('Staffing capacity',r['staffing'].staffing.tolist(),key='staffing',format_func=lambda x:f'{x}%')
d.selectbox('Forecast horizon',r['horizon'].months.tolist(),key='horizon',format_func=lambda x:f'{x} months')
e.selectbox('SLA target',r['sla'].business_days.tolist(),key='sla',format_func=lambda x:f'{x} days')
f.selectbox('Demand profile',r['profile'].demand_profile.tolist(),key='profile')
focus=st.selectbox('Vendor focus',['Preferred bidder',*VENDORS],key='focus',help='Comparison visuals retain all three vendors; focus controls the KPIs and funnel.')
args=tuple(st.session_state[k] for k in ['complexity','volume','staffing','profile','horizon','sla'])
m=load(*args); weights={k:st.session_state['w_'+k] for k in DIMENSIONS}; s,norm,lead=summarize(m,r['vendors'],weights,defaults)
who=lead if focus=='Preferred bidder' else focus
if who is None: who=s.index[0]
v=s.loc[who]
fmt=lambda x:f'{x:,.0f}'
pct=lambda x:f'{x:.1%}'
usd=lambda x:f'${x:,.0f}'
mm=lambda x:f'${x/1e6:,.2f}M'
st.caption(f'{args[0]}  •  {fmt(v.received)} incoming applications per vendor  •  {args[3]} demand  •  KPI focus: {who}')
for col,(label,value,help_) in zip(st.columns(6),[('Preferred bidder',lead or 'None','Highest score among eligible vendors'),('Weighted score',f'{v.score:.1f}/100',who),('Cost / resolved',usd(v.unit_cost),who),('SLA attainment',pct(v.sla_rate),'Target ≥95%; resolved cases only'),('Open applications',fmt(v.backlog),f'{fmt(v.overdue)} overdue'),('Activated accounts',fmt(v.activated),who)]):
    col.metric(label,value,help=help_)

def title(t): st.markdown(f'<div class="panel-title">{t}</div>',unsafe_allow_html=True)
def chart(fig,height=270):
    fig.update_layout(height=height,margin=dict(l=12,r=12,t=12,b=12),paper_bgcolor='white',plot_bgcolor='white',font=dict(family='Arial',size=12,color='#17334E'),legend=dict(orientation='h',y=-.23,x=0),hovermode='closest')
    fig.update_xaxes(gridcolor='#E8EEF3');fig.update_yaxes(gridcolor='#E8EEF3',zerolinecolor='#E8EEF3')
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'displaylogo':False,'modeBarButtonsToRemove':['lasso2d','select2d']})

def trend(field, demand=False, bars=False, rate=False):
    fig=go.Figure()
    for name in VENDORS:
        df=m[m.vendor==name]; opacity=1 if focus=='Preferred bidder' or name==who else .4
        kw=dict(x=df.month,y=df[field],name=name,opacity=opacity)
        fig.add_trace(go.Bar(**kw,marker_color=colors[name]) if bars else go.Scatter(**kw,mode='lines+markers',line=dict(color=colors[name],width=2.5)))
    if demand:
        df=m[m.vendor==VENDORS[0]];fig.add_scatter(x=df.month,y=df.received,name='Incoming demand',mode='lines',line=dict(color='#B28138',dash='dash'))
    if rate: fig.add_hline(y=.95,line_dash='dash',line_color='#B28138');fig.update_yaxes(tickformat='.0%',range=[0,1.05])
    else: fig.update_yaxes(rangemode='tozero',tickformat=',')
    fig.update_layout(barmode='group',hovermode='x unified');chart(fig)

def ranking():
    t=s.sort_values('score');fig=go.Figure(go.Bar(y=t.index,x=t.score,orientation='h',marker_color=[colors[x] for x in t.index],text=t.score.round(1),textposition='outside',cliponaxis=False));fig.update_xaxes(range=[0,110],title='Weighted score / 100');chart(fig,225)

def funnel():
    fields=['received','resolved','approved','activated']; names=['Applications received','Resolved','Approved','Activated']; vals=[int(v[k]) for k in fields]
    fig=go.Figure(go.Funnel(y=names,x=vals,textinfo='value+percent initial',marker=dict(color=['#163E65','#157987','#44A5A6','#8ACAC3']),connector=dict(line=dict(color='#E1E9ED'))));chart(fig,245)
    st.caption(f'{who} • {fmt(v.manual_resolved)} manual reviews (subset of resolved) • {fmt(v.backlog)} still open')

METRICS=[('SLA attainment','sla_rate',pct),('Average turnaround','turnaround',lambda x:f'{x:.1f} d'),('First-pass quality','quality',pct),('Exception rate','exception_rate',pct),('Completion rate','completion_rate',pct),('Open cases','backlog',fmt),('Overdue open','overdue',fmt),('Cost / resolved','unit_cost',usd)]
targets=r['kpi_targets'].set_index('metric')
def cell_style(x,key):
    if key not in targets.index:return ''
    q=targets.loc[key];good=x>=q.good if q.direction=='higher' else x<=q.good;warn=x>=q.warning if q.direction=='higher' else x<=q.warning
    return 'background-color:'+('#DCEEE3' if good else '#FFF0C9' if warn else '#F7DEDA')+';color:#17334E'
def matrix():
    values=pd.DataFrame({name:{label:format_(s.loc[name,key]) for label,key,format_ in METRICS} for name in VENDORS})
    styles=pd.DataFrame({name:{label:cell_style(s.loc[name,key],key) for label,key,_ in METRICS} for name in VENDORS})
    st.dataframe(values.style.apply(lambda _:styles,axis=None),use_container_width=True,height=320)
    st.caption('Green = target met • Amber = watch • Red = below target')

def recommendation():
    if lead is None: st.error('No vendor passes mandatory due diligence.');return
    x=s.loc[lead]; msg=f'{lead} leads eligible bidders with {x.score:.1f}/100, {pct(x.sla_rate)} SLA attainment and {fmt(x.overdue)} overdue cases.'
    if x.sla_rate < .95: st.warning(msg+' Capacity remediation required before award.')
    else: st.success(msg+' Recommendation remains subject to validated due diligence.')

def vendor_cards():
    for col,name in zip(st.columns(3),s.index):
        x=s.loc[name]
        with col,st.container(border=True):
            title(x.vendor_name);st.caption(x.status);st.metric('Weighted score',f'{x.score:.1f}/100')
            st.markdown(f'**{usd(x.unit_cost)}** per resolved case  ·  **{mm(x.spend)}** projected spend  \n**{x.go_live_weeks} weeks** to go live  ·  **{x.risk}** risk  \nMandatory gates: **{x.gate}**')

def cost_chart():
    fig=go.Figure();t=s.reindex(VENDORS)
    for field,label,color in [('fixed_spend','Fixed capacity','#163E65'),('variable_spend','Variable processing','#49A6A8')]:fig.add_bar(x=t.index,y=t[field]/1e6,name=label,marker_color=color)
    fig.update_layout(barmode='stack');fig.update_yaxes(title='USD millions');chart(fig)

def table(rows):
    st.dataframe(pd.DataFrame({name:{label:fn(s.loc[name]) for label,fn in rows} for name in VENDORS}),use_container_width=True)

if page=='Vendor Assessment':
    a,b=st.columns([1,1.45])
    with a,st.container(border=True):title('Weighted vendor score');ranking();st.caption(' | '.join(f'{labels[k]} {norm[k]:.0%}' for k in DIMENSIONS))
    with b,st.container(border=True):title('Monthly onboarding performance simulation');trend('resolved',demand=True)
    a,b,c=st.columns([1,1.2,1.15])
    with a,st.container(border=True):title('Onboarding outcome funnel');funnel()
    with b,st.container(border=True):title('KPI performance matrix');matrix()
    with c,st.container(border=True):title('Backlog & capacity stress test');trend('backlog',bars=True)
    vendor_cards();recommendation()
elif page=='Performance Simulation':
    a,b=st.columns(2)
    with a,st.container(border=True):title('Incoming demand vs. completed cases');trend('resolved',demand=True)
    with b,st.container(border=True):title('End-of-month backlog');trend('backlog',bars=True)
    a,b=st.columns(2)
    with a,st.container(border=True):title('Monthly SLA attainment');trend('sla_rate',rate=True)
    with b,st.container(border=True):title('Overdue unresolved applications');trend('overdue',bars=True)
    a,b=st.columns(2)
    with a,st.container(border=True):title('Onboarding outcomes');funnel()
    with b,st.container(border=True):title('Operational KPI comparison');matrix()
    title('Monthly operational drill-down');month=st.selectbox('Month',m.sort_values('monthno').month.unique())
    selected=m[m.month==month].set_index('vendor').reindex(VENDORS)
    st.dataframe(pd.DataFrame({name:{label:format_(selected.loc[name,key]) for label,key,format_ in [('Received','received',fmt),('Capacity','capacity',fmt),('Resolved','resolved',fmt),('Closing backlog','backlog',fmt),('Overdue open','overdue',fmt),('Approved','approved',fmt),('Activated','activated',fmt),('Manual reviews','manual_resolved',fmt),('On-time resolved','on_time',fmt),('SLA attainment','sla_rate',pct),('Average turnaround','turnaround',lambda x:f'{x:.1f} d'),('Operating spend','spend',usd)]} for name in VENDORS}),use_container_width=True)
elif page=='Risk & Compliance':
    a,b=st.columns(2)
    with a,st.container(border=True):
        title('Mandatory due diligence gates');g=r['control_assessments'].pivot(index='control',columns='vendor',values='status').reindex(columns=VENDORS)
        st.dataframe(g.style.apply(lambda col:col.map(lambda x:'background-color:#DCEEE3' if x=='Pass' else 'background-color:#FFF0C9')),use_container_width=True);st.caption('Pending gates exclude a vendor from the preferred-bidder decision.')
    with b,st.container(border=True):title('Operational risk indicators');matrix()
    with st.container(border=True):title('Overdue open applications by month');trend('overdue',bars=True)
    vendor_cards();recommendation()
elif page=='Cost Analysis':
    a,b=st.columns(2)
    with a,st.container(border=True):title('Projected operating expenditure');cost_chart()
    with b,st.container(border=True):
        title('Unit economics comparison');table([('Fixed expense',lambda x:mm(x.fixed_spend)),('Variable expense',lambda x:mm(x.variable_spend)),('Total spend',lambda x:mm(x.spend)),('Resolved cases',lambda x:fmt(x.resolved)),('Cost / resolved',lambda x:usd(x.unit_cost)),('Cost / activation',lambda x:usd(x.activation_cost))])
    with st.container(border=True):title('Monthly operating spend');trend('spend',bars=True)
    vendor_cards();st.caption('Excludes transition fees, inflation, taxes, bank-retained oversight and exit costs.')
elif page=='Weighted Scorecard':
    a,b=st.columns(2)
    with a,st.container(border=True):
        title('Evaluation weight sensitivity');st.caption('Relative weights are normalized to 100%. All-zero inputs revert to the defaults.')
        for k in DIMENSIONS:st.slider(labels[k],0,100,step=5,key='w_'+k)
        st.button('Reset weights',on_click=reset_weights)
    with b,st.container(border=True):title('Current vendor ranking');ranking();recommendation()
    title('Detailed weighted scorecard')
    detail=s[DIMENSIONS].T.reindex(DIMENSIONS).rename(index=labels);detail.insert(0,'Weight %',(norm*100).rename(index=labels));detail.loc['Weighted score']=[100,*s.score.tolist()];st.dataframe(detail.round(2),use_container_width=True)
elif page=='Scenarios':
    title('Stress-test comparison');st.caption('Compare the current settings with any saved scenario. Each vendor receives the same demand within a scenario.')
    names=st.multiselect('Compare saved scenarios',r['scenario_presets'].name.tolist(),default=['Business as usual','Complex onboarding','Operational disruption'])
    frames=[s.assign(scenario='Current settings').reset_index()]
    for name in names:
        q=r['scenario_presets'].set_index('name').loc[name];df=load(q.complexity,int(q.volume),int(q.staffing),q.demand_profile,int(q.horizon),int(q.sla));res,_,_=summarize(df,r['vendors'],weights,defaults);frames.append(res.assign(scenario=name).reset_index())
    comp=pd.concat(frames,ignore_index=True)
    field=st.selectbox('Comparison metric',['score','sla_rate','backlog','unit_cost','spend','activated'],format_func=lambda x:{'score':'Weighted score','sla_rate':'SLA attainment','backlog':'Closing backlog','unit_cost':'Cost per resolved case','spend':'Projected spend','activated':'Activated accounts'}[x])
    fig=go.Figure()
    for name in VENDORS:
        t=comp[comp.vendor==name];fig.add_bar(x=t.scenario,y=t[field],name=name,marker_color=colors[name])
    fig.update_layout(barmode='group');
    if field=='sla_rate':fig.update_yaxes(tickformat='.0%')
    chart(fig,350)
    st.dataframe(comp[['scenario','vendor','rank','score','sla_rate','backlog','unit_cost','spend','status']].round(3),hide_index=True,use_container_width=True)
    st.download_button('Export scenario comparison',comp.to_csv(index=False),'scenario_comparison.csv','text/csv')
else:
    title('Model assumptions & source data')
    st.markdown('''**Demand and capacity.** Identical vendor demand; 22 business days per month, uniform daily arrivals, a common ramp of 93%, 97%, then 100%. Complexity scales processing workload, route shares and first-pass quality. Staffing scales capacity and fixed costs.

**Queue simulation.** Daily cohorts follow standard, manual and extended-review pathways; the oldest eligible cohort is processed up to daily capacity. Unresolved applications carry forward. Minimum elapsed durations are 1/2 days for standard, 3 for manual, and 5/6 for extended review (depending on vendor). Manual review includes extended exceptions.

**Scoring.** Operations = 50% resolved-only SLA + 25% completion + 25% first-pass quality, scaled to 100. Commercial = lowest unit cost / vendor unit cost × 100. All other dimension scores are illustrative. Mandatory gate status is independent of weighted rank.

**Limitations.** Deterministic estimates, not probabilistic forecasts; no client abandonment, outages, rework, holidays, random arrivals or independent vendor evidence. Approval and activation are shared policy assumptions. Resolved-only SLA excludes overdue open cases, which are shown separately. Vendor alternatives must not be summed.''')
    for label,key in [('Vendor input parameters','vendors'),('Complexity parameters','complexity_assumptions'),('Seasonality and ramp','month_assumptions'),('Default evaluation weights','weights'),('KPI thresholds','kpi_targets'),('Source metadata','model_metadata')]:
        with st.expander(label,expanded=key=='vendors'):st.dataframe(r[key],hide_index=True,use_container_width=True)

st.divider()
a,b=st.columns([3,1]);a.caption('GLOBALBANK • Synthetic scenario data from the original Power BI project • SQLite read-only • No live bank data')
b.download_button('Export selected monthly data',m.to_csv(index=False),'vendor_monthly_forecast.csv','text/csv',use_container_width=True)
