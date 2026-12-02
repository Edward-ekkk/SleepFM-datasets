"""Create citation/license index from official API evidence and official pages."""
from pathlib import Path
import json
B=Path(__file__).resolve().parents[1]
api={x['dataset_id']:x for x in json.loads((B/'catalog/source_attribution_api_evidence.json').read_text(encoding='utf-8'))}
phys='Pollard, T., Moody, B. E., Lehman, L., Gow, B., Fernandes, C., Xie, C., Johnson, A., Mark, R. G., and Heldt, T. (2026). PhysioNet as a global platform for biomedical research. Nature Health. https://doi.org/10.1038/s44360-026-00096-z'
def row(id,title,creators,doi,url,license,license_url,citation,extra=None):
 r={'dataset_id':id,'title':title,'creators':creators,'version_doi':doi,'source_url':url,'license_spdx_or_id':license,'license_url':license_url,
    'dataset_attribution':citation,'modified_copy_notice':'Dataset snapshot includes QC catalogs and, where indicated, resampled/deidentified derivatives; source creators do not endorse these modifications.',
    'verified_date':'2026-11-29','evidence_urls':[url],'license_applies_per_dataset_not_repository_code':True}
 if extra:r.update(extra)
 return r
records=[]
records.append(row('MITBIH_PSG','MIT-BIH Polysomnographic Database',['George Moody'],'10.13026/C23K5S','https://physionet.org/content/slpdb/1.0.0/','ODC-By-1.0','https://physionet.org/content/slpdb/view-license/1.0.0/',
 'Moody, G. (1999). MIT-BIH Polysomnographic Database, version 1.0.0. PhysioNet. https://doi.org/10.13026/C23K5S',
 {'additional_requested_citation':'Ichimaru Y, Moody GB. Development of the polysomnographic database on CD-ROM. Psychiatry and Clinical Neurosciences 53:175-177 (1999).','additional_citation_source_url':'http://ecg.mit.edu/george/publications/slpdb-pcn-1999.pdf','platform_citation':phys}))
ucd=api['UCDDB']['metadata'];names=[(x.get('givenName','')+' '+x.get('familyName','')).strip() for x in ucd['creators']]
records.append(row('UCDDB',ucd['titles'][0]['title'],names,'10.13026/C26C7D','https://physionet.org/content/ucddb/1.0.0/','ODC-By-1.0','https://physionet.org/content/ucddb/view-license/1.0.0/',
 'McNicholas W, Doherty L, Ryan S, Garvey J, Boyle P, Chua E. St. Vincent\'s University Hospital / University College Dublin Sleep Apnea Database, version 1.0.0. PhysioNet. https://doi.org/10.13026/C26C7D',
 {'creator_evidence_url':api['UCDDB']['url'],'metadata_publication_year':2004,'landing_page_version_release_date':'2007-10-09','metadata_date_note':'DataCite year and current version landing-page date differ; citation omits a guessed unified year.','platform_citation':phys,
  'acknowledgment_roles':{'Walter McNicholas':'clinical study direction','Liam Doherty, Silke Ryan, John Garvey':'clinical/demographic collection','Patricia Boyle':'PSG scoring','Eric Chua':'de-identification and archiving','Conor Heneghan':'listed project contact, not added to DOI creator list'}}))
records.append(row('APNEA_ECG','Apnea-ECG Database',['George Moody','Roger Mark'],'10.13026/C23W2R','https://physionet.org/content/apnea-ecg/1.0.0/','ODC-By-1.0','https://physionet.org/content/apnea-ecg/view-license/1.0.0/',
 'Moody G, Mark R. Apnea-ECG Database, version 1.0.0 (2000). PhysioNet. https://doi.org/10.13026/C23W2R',
 {'additional_requested_citation':'Penzel T, Moody GB, Mark RG, Goldberger AL, Peter JH. The Apnea-ECG Database. Computers in Cardiology 2000;27:255-258.','additional_citation_source_url':'http://ecg.mit.edu/george/publications/apnea-ecg-cinc-2000.pdf','platform_citation':phys,'clinical_data_contributor':'Thomas Penzel, University of Marburg'}))
records.append(row('PSG_IPA','PSG-IPA: A PolySomnoGraphic Inter-scorer Performance Assessment database',['Diego Alvarez-Estevez'],'10.13026/esx0-nw71','https://physionet.org/content/psg-ipa/1.0.0/','CC-BY-4.0','https://physionet.org/content/psg-ipa/view-license/1.0.0/',
 'Alvarez-Estevez D. (2026). PSG-IPA: A PolySomnoGraphic Inter-scorer Performance Assessment database, version 1.0.0. PhysioNet. https://doi.org/10.13026/esx0-nw71',
 {'additional_requested_citation':'Alvarez-Estevez D, Rijsman RM. (2022). Computer-assisted analysis of polysomnographic recordings improves inter-scorer associated agreement and scoring times. PLOS ONE 17(9):e0275530. https://doi.org/10.1371/journal.pone.0275530','additional_citation_source_url':'https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0275530','original_publication_authors':['Diego Alvarez-Estevez','Roselyne M. Rijsman'],'source_citation_typo_resolved':'Dataset page gives initial A for its paper reference; original PLOS page gives D.','platform_citation':phys}))
ap=api['APNIWAVE']['metadata'];names=[x['name'] for x in ap['creators']]
records.append(row('APNIWAVE',ap['title'],names,ap['doi'],'https://zenodo.org/records/7703322','CC-BY-NC-SA-4.0','https://creativecommons.org/licenses/by-nc-sa/4.0/',
 '; '.join(names)+'. (2023). '+ap['title']+'. Zenodo. https://doi.org/'+ap['doi'],
 {'creator_license_evidence_url':api['APNIWAVE']['url'],'noncommercial_condition':True,'share_alike_condition':True,'license_note':'Keep attribution and license link, mark changes, and preserve NonCommercial/ShareAlike terms for adapted material.'}))
sl=api['isleeps_combined']['metadata'];names=[x['full_name'] for x in sl['authors']]
records.append(row('isleeps_combined',sl['title'],names,sl['doi'],sl['url_public_html'],'CC-BY-4.0',sl['license']['url'],
 '; '.join(names)+'. (2025). '+sl['title']+', version 2. Figshare. https://doi.org/'+sl['doi'],
 {'creator_license_evidence_url':api['isleeps_combined']['url'],'version_published_date':sl['published_date'],'cohort_description':'Indian ischemic stroke patients; not the HMC Netherlands PSG-IPA cohort.'}))
records.append(row('hugcdn2014_oxi','APNEA HRV+SPO2 DATASET',['Gabriel Juliá-Serdá','Javier Navarro-Esteva','Antonio G. Ravelo-García'],'10.17632/cdxs63gdzc.1','https://data.mendeley.com/datasets/cdxs63gdzc/1','CC-BY-4.0','https://creativecommons.org/licenses/by/4.0/',
 'Juliá-Serdá G, Navarro-Esteva J, Ravelo-García AG. (2023). APNEA HRV+SPO2 DATASET, version 1. Mendeley Data. https://doi.org/10.17632/cdxs63gdzc.1',
 {'source_clinical_provider':'Dr. Negrín University Hospital, Las Palmas de Gran Canaria, Spain','published_date':'2023-04-24'}))
output={'schema_version':1,'verified_date':'2026-11-29','datasets':records,'scope':'Seven sources requested for release review. Respiration/OSASUD and neonatal/pediatric sources are handled by the other review agents.',
        'release_notice':'The repository code license does not replace individual dataset licenses. Preserve the source attribution and license alongside each data family and mark derivative transformations.',
        'common_physionet_citation':phys}
(B/'catalog/source_attributions.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'datasets':len(records),'output':'catalog/source_attributions.json'}))
