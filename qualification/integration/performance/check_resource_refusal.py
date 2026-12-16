"""Only the bounded source guard; no graph evaluation, store or API retry."""
import sys,json,traceback
from pathlib import Path
R=Path(__file__).resolve().parents[3];sys.path[:0]=[str(R),str(R/'tests')]
from t07_cases import SOURCE
from src.clinloop_engine.coverage_context import CoverageContext
rows=[{'resourceType':'Patient','id':'p'}]+[{'resourceType':'DiagnosticReport','id':'r'+str(i),'status':'final','subject':{'reference':'Patient/p'}} for i in range(2500)]
try:CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in rows]},SOURCE);raise AssertionError('source guard unexpectedly accepted')
except ValueError as error:print(json.dumps({'resources':len(rows),'source_limit':1000,'refusal_type':type(error).__name__,'traceback':traceback.format_exc(),'graph_evaluated':False,'database_opened':False},indent=2))
