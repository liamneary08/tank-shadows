"""Download official EIA series (free, no key): Cushing stocks, Midwest stocks, WTI spot price."""
import requests,pathlib
D=pathlib.Path(__file__).parent/'data'; D.mkdir(exist_ok=True)
for name,sid in {'cushing':'W_EPC0_SAX_YCUOK_MBBLw','padd2':'WCESTP21w','padd3':'WCESTP31w','padd2runs':'WCRRIP22w','wti':'RWTCd','WGTSTP21':'WGTSTP21w',
  'EMM_EPMR_PTE_NUS_DPG':'EMM_EPMR_PTE_NUS_DPGw','EMM_EPMR_PTE_R20_DPG':'EMM_EPMR_PTE_R20_DPGw','EMM_EPMR_PTE_YORD_DPG':'EMM_EPMR_PTE_YORD_DPGw'}.items():
    r=requests.get(f'https://www.eia.gov/dnav/pet/hist_xls/{sid}.xls',timeout=60); r.raise_for_status(); (D/f'{name}.xls').write_bytes(r.content); print(name,len(r.content))
