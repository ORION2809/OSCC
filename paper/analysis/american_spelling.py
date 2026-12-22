import re
P='/mnt/project-files/oscc-paper/source/'
M=dict(artefact='artifact',catalogue='catalog',centre='center',grey='gray',haematoxylin='hematoxylin',harmonising='harmonizing',labelled='labeled',labelling='labeling',unlabelled='unlabeled',licence='license',normalisation='normalization',recognise='recognize',regularised='regularized',summarise='summarize',summarised='summarized',tumour='tumor',colour='color',neighbour='neighbor',favour='favor',behaviour='behavior',judgement='judgment',generalise='generalize',optimise='optimize',minimise='minimize',standardised='standardized',randomised='randomized',characterise='characterize',calibre='caliber',programme='program',analysed='analyzed',modelling='modeling')
def am(t):
    for a,b in M.items():
        for x,y in ((a,b),(a.capitalize(),b.capitalize())): t=re.sub(r'\b'+x+r'(s?)\b',y+r'\1',t)
    return t
if __name__=='__main__':
    s=open(P+'MANUSCRIPT.src.md').read(); body,ref=s.split('## References'); body=am(body)
    body,leg=body.split('## Figure legends'); figs=re.findall(r'(!\[\]\((figures/[^)]+)\)\n\n\*\*Figure (\d)\.\*\*[^\n]+)',leg); assert len(figs)==5
    ps=body.split('\n\n')
    for blk,_,n in sorted(figs,key=lambda f:-int(f[2])):
        i=next(i for i,p in enumerate(ps) if re.search(r'Figure '+n+r'\b',p)); ps.insert(i+1,blk)
    body='\n\n'.join(ps)
    assert body.count('\n\n## Introduction\n')==1
    body=body.replace('\n\n## Introduction\n','\n\n**Keywords:** oral squamous cell carcinoma; computational pathology; digital pathology; foundation models; domain shift; external validation\n\n## Introduction\n')
    body=body.replace('## Declaration of generative AI and AI-assisted technologies\n','## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process\n')
    a='[To be completed by the authors. The study used only public, de-identified data.]'; assert a in body
    body=body.replace(a,"[To be completed by the authors, in the journal's forms:]\n\n**Ethics approval and consent.** The study used only public, de-identified data. [State whether an ethics committee waived review, with date and number, or why none was needed.]\n\n**Funding.** [If true: The author(s) received no specific funding for this work.]\n\n**Declarations of interest.** [Each author's employer and role, and any financial or personal interest; or: none.]\n\n**Author contributions.** [Initials and tasks of every author. Each must have designed the work, acquired data or helped interpret the results; drafted or revised the text; approved the final version; and agreed to answer for it.]")
    open(P+'MANUSCRIPT.src.md','w').write(body.rstrip()+'\n\n## References'+ref)
    t=open(P+'SUPPLEMENT_ADDITIONS.md').read(); open(P+'SUPPLEMENT_ADDITIONS.md','w').write(am(t))
