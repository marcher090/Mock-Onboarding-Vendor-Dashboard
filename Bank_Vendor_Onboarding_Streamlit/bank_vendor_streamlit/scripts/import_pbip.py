"""Migrate the exact embedded Power BI data to SQLite. Standard library only.
Usage: python scripts/import_pbip.py path/to/original.zip [output.db]
"""
import argparse, base64, csv, hashlib, io, json, re, sqlite3, zlib, zipfile
from pathlib import Path

def ident(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')

def import_model(source, output):
    with zipfile.ZipFile(source) as archive:
        model = json.loads(archive.read('BankVendorBI/BankVendor.SemanticModel/model.bim'))
        check = json.loads(archive.read('BankVendorBI/DefaultScenarioCheck.json'))
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'Remove or rename {output} before rebuilding.')
    with sqlite3.connect(output) as con:
        for table in model['model']['tables']:
            name = ident(table['name'])
            columns = table['columns']
            names = [ident(c['name']) for c in columns]
            types = [{'string':'TEXT','int64':'INTEGER','double':'REAL'}[c['dataType']] for c in columns]
            definition = ', '.join(f'"{n}" {t} NOT NULL' for n,t in zip(names,types))
            if name == 'simulation':
                definition += ', PRIMARY KEY (complexity, volume, staffing, demand_profile, vendor, monthno)'
            if name == 'vendors': definition += ', PRIMARY KEY (vendor)'
            con.execute(f'CREATE TABLE "{name}" ({definition})' + (' WITHOUT ROWID' if name=='simulation' else ''))
            expr = table['partitions'][0]['source']['expression']
            if name == 'simulation':
                chunks = [line.strip().strip(',').strip('"') for line in expr[2:expr.index('    }),')]]
                raw = zlib.decompress(base64.b64decode(''.join(chunks)), -15)
                reader = csv.reader(io.StringIO(raw.decode('utf-8')))
                assert next(reader) == [c['name'] for c in columns]
                rows = reader
                digest = hashlib.sha256(raw).hexdigest()
            else:
                literal = expr[1].split('}, ', 1)[1].rsplit('),',1)[0]
                rows = json.loads(literal.replace('{','[').replace('}',']'))
            casts = {'TEXT':str,'INTEGER':int,'REAL':float}
            con.executemany(f'INSERT INTO "{name}" VALUES ({",".join("?" for _ in names)})',
                            (tuple(casts[t](v) for t,v in zip(types,row)) for row in rows))
        con.executescript('''
        CREATE TABLE weights (dimension TEXT PRIMARY KEY, label TEXT, default_weight INTEGER);
        CREATE TABLE control_assessments (vendor TEXT REFERENCES vendors(vendor), control TEXT, status TEXT, PRIMARY KEY(vendor,control));
        CREATE TABLE complexity_assumptions (complexity TEXT PRIMARY KEY, workload REAL, approval_rate REAL);
        CREATE TABLE month_assumptions (monthno INTEGER PRIMARY KEY, season_multiplier REAL, ramp_multiplier REAL);
        CREATE TABLE scenario_presets (name TEXT PRIMARY KEY, complexity TEXT, volume INTEGER, staffing INTEGER, demand_profile TEXT, horizon INTEGER, sla INTEGER);
        CREATE TABLE model_metadata (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE default_scenario_check (vendor TEXT PRIMARY KEY, received INTEGER, resolved INTEGER, backlog INTEGER, overdue INTEGER, sla REAL, cost_per_resolved REAL, activated INTEGER, quality REAL, completion REAL, weighted_score REAL);
        CREATE TABLE kpi_targets (metric TEXT PRIMARY KEY, good REAL, warning REAL, direction TEXT);
        ''')
        con.executemany('INSERT INTO weights VALUES (?,?,?)', [('compliance','Regulatory compliance',25),('operations','Operational performance',20),('technology','Technology & integration',15),('security','Information security',15),('commercial','Commercial proposition',15),('implementation','Implementation readiness',10)])
        controls=['KYC / AML control design','Information security review','Audit and access rights','Business continuity evidence','Data handling and privacy']
        con.executemany('INSERT INTO control_assessments VALUES (?,?,?)', [(v,c,'Pending' if v=='Northstar' and i in (0,3) else 'Pass') for v in ('Meridian','Apex','Northstar') for i,c in enumerate(controls)])
        con.executemany('INSERT INTO complexity_assumptions VALUES (?,?,?)',[('Simple',.83,.91),('Balanced',1,.88),('Complex',1.22,.84)])
        con.executemany('INSERT INTO month_assumptions VALUES (?,?,?)',[(i+1,x,[.93,.97,1][min(i,2)]) for i,x in enumerate([.90,.91,.96,.99,1.02,1.04,1.02,1.04,1.08,1.10,1.03,.91])])
        con.executemany('INSERT INTO scenario_presets VALUES (?,?,?,?,?,?,?)',[(name,mix,vol,staff,'Seasonal',12,3) for name,mix,vol,staff in [('Business as usual','Balanced',12000,100),('High-volume growth','Balanced',20000,100),('Complex onboarding','Complex',18000,100),('Operational disruption','Complex',18000,80),('Capacity expansion','Complex',22000,130)]])
        con.executemany('INSERT INTO model_metadata VALUES (?,?)', [('source','Bank_Vendor_Onboarding_PowerBI.zip'),('simulation_csv_sha256',digest),('business_days_per_month','22'),('activation_rate','0.99'),('initial_backlog','0'),('quality_complexity_adjustment','0.035'),('status','Synthetic / illustrative')])
        con.executemany('INSERT INTO default_scenario_check VALUES (?,?,?,?,?,?,?,?,?,?,?)',[tuple(r[k] for k in ['vendor','received','resolved','backlog','overdue','sla','cost_per_resolved','activated','quality','completion','weighted_score']) for r in check])
        con.executemany('INSERT INTO kpi_targets VALUES (?,?,?,?)',[('sla_rate',.95,.90,'higher'),('turnaround',2.5,3.5,'lower'),('quality',.95,.93,'higher'),('exception_rate',.04,.06,'lower'),('completion_rate',.98,.94,'higher'),('overdue',100,1000,'lower')])
        assert con.execute('SELECT count(*) FROM simulation').fetchone()[0]==119448
        assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    print(f'Created {output}: 119,448 exact embedded simulation rows.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source');p.add_argument('output',nargs='?',default=str(Path(__file__).resolve().parents[1]/'bank_vendor.db')); a=p.parse_args();import_model(a.source,a.output)
