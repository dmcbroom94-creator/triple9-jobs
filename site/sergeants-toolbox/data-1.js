
function norm(s){return (s||'').toLowerCase();}
function escHtml(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
/* OFFENCES loaded from offences-data.js */;
var CASES=[{"theme": "Charging & sufficiency", "case": "R v DPP ex p Kebilene", "cite": "[1999] UKHL 43; [2000] 2 AC 326", "status": "bailii", "principle": "About the DPP's consent to a prosecution, not reasons for an NFA: a consent decision is challengeable only in exceptional circumstances (dishonesty, bad faith or similar).", "when": "Consent-required offences. Do not cite Kebilene for whether reasons are owed for a decision not to prosecute."}, {"theme": "Charging & sufficiency", "case": "R v DPP ex p Manning", "cite": "[2001] QB 330", "status": "bailii", "principle": "The CPS decision not to prosecute after an unlawful-killing inquest verdict was quashed — the reasoning did not grapple with the inquest evidence and Article 2 duties.", "when": "Death cases and decisions after an unlawful-killing verdict. It is not a general 'reasons on reversal' rule."}, {"theme": "Charging & sufficiency", "case": "R v Commissioner of Police of the Metropolis, ex p Blackburn", "cite": "[1968] 2 QB 118", "status": "notheld", "principle": "Chief constables have a broad discretion in enforcing the law and deploying resources; courts intervene only where that discretion is exercised unlawfully — it is not a blanket immunity from challenge.", "when": "When challenged on non-enforcement or priorities — discretion is wide, but a blanket policy fettering it can still be unlawful."}, {"theme": "Charging & sufficiency", "case": "R v Killick", "cite": "[2011] EWCA Crim 1608", "status": "bailii", "principle": "A victim has a right to seek a review of a CPS decision not to prosecute; the Victims' Right to Review scheme (from 5 June 2013) gives effect to it.", "when": "When a victim challenges an NFA — they have a right to request a review, not a guarantee of prosecution."}, {"theme": "Charging & sufficiency", "case": "R v Galbraith", "cite": "[1981] 1 WLR 1039", "status": "notheld", "principle": "A case should be stopped if the evidence, taken at its highest, is such that a jury properly directed could not properly convict.", "when": "The trial 'no case to answer' test. It is not the CPS Full Code realistic-prospect test — do not use it as the charging threshold."}, {"theme": "Charging & sufficiency", "case": "R v Gujra", "cite": "[2012] UKSC 52", "status": "bailii", "principle": "The CPS policy of taking over private prosecutions and discontinuing those failing the evidential or public-interest stage was lawful (upheld 3–2).", "when": "Private prosecutions the CPS is asked to take over — not general guidance on applying the Code."}, {"theme": "Disclosure", "case": "R v H and C", "cite": "[2004] UKHL 3; [2004] 2 AC 134", "status": "bailii", "principle": "The “golden rule”: full disclosure of material that weakens the prosecution case or strengthens the defence; public interest immunity requires a structured court process, and special counsel is a last resort only.", "when": "Every file review — the supervisor must ask whether unused material has been considered and disclosed or scheduled."}, {"theme": "Disclosure", "case": "R v Ward", "cite": "[1993] 1 WLR 619", "status": "notheld", "principle": "Pre-CPIA authority on the prosecution's disclosure duty. The modern test is the CPIA 1996 test: material reasonably capable of undermining the prosecution case or assisting the defence.", "when": "File review — apply the CPIA test to material in police/CPS possession; Ward does not make every other agency's material automatically disclosable."}, {"theme": "Disclosure", "case": "R v Keane", "cite": "[1994] 1 WLR 746", "status": "notheld", "principle": "The court, not the prosecution, decides whether material should be withheld on public interest grounds.", "when": "When a supervisor is tempted to withhold sensitive material — that is a court decision, not a police one."}, {"theme": "Charging & sufficiency", "case": "R v Durham Constabulary ex p R", "cite": "[2005] UKHL 21", "status": "bailii", "principle": "The youth reprimand/warning scheme did not breach Article 6. Note the modern youth caution is different: it needs an admission and an appropriate adult present.", "when": "Youth out-of-court disposals — check admission and appropriate-adult requirements before a youth caution."}, {"theme": "Disclosure", "case": "R (T) v Chief Constable of Greater Manchester", "cite": "[2014] UKSC 35", "status": "bailii", "principle": "Blanket disclosure of cautions/convictions on DBS checks breaches Article 8; disclosure must be proportionate.", "when": "Cautions and convictions follow people — the supervisor's disposal decision has consequences beyond the case."}, {"theme": "Custody & time limits", "case": "R v Governor of Brockhill Prison ex p Evans", "cite": "[2000] UKHL 48", "status": "bailii", "principle": "Detention beyond the lawful period is unlawful even if the error was made in good faith.", "when": "PACE clock management — a supervisor who lets the clock expire exposes the force to civil liability (see DG7 §8)."}, {"theme": "Custody & time limits", "case": "R v Samuel", "cite": "[1988] QB 615; (1988) 87 Cr App R 232", "status": "notheld", "principle": "Denial of legal advice — “one of the most important and fundamental rights of a citizen” — can lead to exclusion of evidence under PACE s.78.", "when": "Custody decisions: the right to legal advice (PACE s.58) is not a formality. Delaying or denying it risks the whole case."}, {"theme": "Custody & time limits", "case": "R v Alladice", "cite": "(1988) 87 Cr App R 380", "status": "notheld", "principle": "Breach of PACE s.58 / Code C (solicitor wrongly denied) does not automatically exclude a confession under s.78 — where the defendant already knew his rights and the solicitor would have added nothing, the confession was admissible.", "when": "The counterpoint to Samuel: a breach does not automatically kill the case, but the supervisor must assess whether the breach affected fairness."}, {"theme": "Interview & admissions", "case": "R v Delaney", "cite": "(1989) 88 Cr App R 338", "status": "notheld", "principle": "A confession obtained in circumstances likely to make it unreliable must be excluded under PACE s.76(2)(b) unless the prosecution proves otherwise — the question is reliability of the circumstances, not whether the confession was true.", "when": "Any interview where vulnerability or missing safeguards may affect reliability — appropriate adult, solicitor and fitness to interview are the supervisor's concern."}, {"theme": "Interview & admissions", "case": "R v Mushtaq", "cite": "[2005] UKHL 25; [2005] 1 WLR 1513", "status": "bailii", "principle": "Oppression (s.76(2)(a)) and unreliability (s.76(2)(b)) are separate exclusion grounds. If the jury think the confession may have been obtained by oppression or in unreliable circumstances, they must disregard it — even if they think it is true.", "when": "When a confession is the main evidence — check how it was obtained, not just whether it rings true."}, {"theme": "Interview & admissions", "case": "R v Fulling", "cite": "[1987] QB 426", "status": "bailii", "principle": "“Oppression” under s.76(2)(a) means something that overbears the suspect's will — it includes improper conduct by the questioner, not just physical threats.", "when": "Interview technique — a supervisor reviewing a confession should ask whether the interview was oppressive."}, {"theme": "Interview & admissions", "case": "R v Beckles", "cite": "[2004] EWCA Crim 2766; [2005] 1 WLR 2829", "status": "bailii", "principle": "Under s.34 CJPOA 1994, the jury must first ask whether the defendant could reasonably have been expected to mention the fact at interview; genuine and reasonable reliance on legal advice prevents an adverse inference — but advice is not a shield if the true reason for silence was having no answer.", "when": "When a suspect gives no comment on legal advice — the supervisor should note whether an adverse inference may later be available, and whether the silence was genuinely on advice."}, {"theme": "Interview & admissions", "case": "Murray v United Kingdom", "cite": "[1996] ECHR 3, (1996) 22 EHRR 29", "status": "bailii", "principle": "Adverse inferences from silence are compatible with Article 6 where properly directed — but the case also found an Article 6 violation on the separate point of denial of access to a lawyer for 48 hours. It concerned the Northern Ireland 1988 Order, not CJPOA 1994 ss.34–37.", "when": "The legal basis for drawing inferences from no comment — relevant to the interview decision."}, {"theme": "Interview & admissions", "case": "R v Cowan", "cite": "[1996] QB 373", "status": "bailii", "principle": "s.35 CJPOA 1994: where a defendant fails to give evidence at trial, the jury may draw such inferences as appear proper, with a careful direction — silence alone cannot prove guilt.", "when": "Trial stage — the s.35 inference regime is separate from s.34 silence at interview."}, {"theme": "Interview & admissions", "case": "R v Argent", "cite": "[1997] 2 Cr App R 27", "status": "bailii", "principle": "An adverse inference under s.34 requires that the fact was one the defendant could reasonably have been expected to mention when questioned.", "when": "Same as Beckles — the “reasonable expectation” threshold is the key question."}, {"theme": "Interview & admissions", "case": "Condron v United Kingdom", "cite": "(2001) 31 EHRR 1", "status": "bailii", "principle": "The Court unanimously held there had been a violation of Article 6(1): a s.34 direction that fails to tell the jury no adverse inference may be drawn if the defendant's silence was explained by reliance on legal advice breaches Article 6.", "when": "Reinforces why legal advice access matters before any inference is drawn."}, {"theme": "Identification, lies & bad character", "case": "R v Turnbull", "cite": "[1977] QB 224", "status": "notheld", "principle": "Identification evidence must be treated with special care; the judge must warn the jury of the dangers of mistaken identification.", "when": "Any case resting on ID evidence (including CCTV identification) — the supervisor should check the Code D procedure was followed."}, {"theme": "Identification, lies & bad character", "case": "R v Lucas", "cite": "[1981] QB 720", "status": "notheld", "principle": "A defendant's lies may be used as evidence of guilt only where the jury is satisfied the lie was deliberate, relates to a material issue, was told because the defendant knew the truth would incriminate them, and there is no innocent explanation.", "when": "When a suspect's account is inconsistent — lies alone do not prove guilt; the Lucas direction matters."}, {"theme": "Identification, lies & bad character", "case": "R v Hanson", "cite": "[2005] EWCA Crim 824", "status": "bailii", "principle": "Bad character enters through the CJA 2003 s.101(1) gateways. The mandatory exclusion duty in s.101(3) — court must exclude if admission would have an adverse effect on fairness — applies only to gateways (d) and (g).", "when": "Previous convictions in the file are not automatically admissible — identify the gateway first."}, {"theme": "Joint enterprise", "case": "R v Jogee", "cite": "[2016] UKSC 8", "status": "bailii", "principle": "Joint enterprise: a secondary party is liable only if they intended to encourage or assist the principal to commit the offence (foresight alone is not enough).", "when": "Group offending — the supervisor must check what each suspect actually intended, not just that they were present."}, {"theme": "Joint enterprise", "case": "R v Gnango", "cite": "[2011] UKSC 59", "status": "bailii", "principle": "A voluntary participant in a shoot-out can be liable for the murder of a bystander shot by the other participant; the Supreme Court restored Gnango's conviction.", "when": "Unusual joint-enterprise facts — a reminder that presence + participation can create liability in unexpected ways."}, {"theme": "Custody & time limits", "case": "Roberts v Chief Constable of Cheshire", "cite": "[1999] EWCA Civ 655; [1999] 1 WLR 662", "status": "bailii", "principle": "First s.40 review ≤6h after detention first authorised; transfer does not restart. Late review = unlawful detention until remedied.", "when": "Custody clock, reviews and bail decisions — check the statutory authority and record the reasoning.", "url": "https://mansfield.bailii.org/ew/cases/EWCA/Civ/1999/655.html"}, {"theme": "Custody & time limits", "case": "R (Manchester Police) v Hookway", "cite": "[2011] EWHC 1578 (Admin)", "status": "bailii", "principle": "HISTORY ONLY: bail time counted then; reversed by Police (Detention and Bail) Act 2011 — bail time does not count now.", "when": "Custody clock, reviews and bail decisions — check the statutory authority and record the reasoning.", "url": "https://beta.bailii.org/ew/cases/EWHC/Admin/2011/1578.html"}, {"theme": "Custody & time limits", "case": "R (G) v DPP", "cite": "[2008] EWCA Civ 28", "status": "bailii", "principle": "Detention needs clear statutory authority; guidance cannot create power. Note s.37(7) since amended for CPS decisions.", "when": "Custody clock, reviews and bail decisions — check the statutory authority and record the reasoning.", "url": "https://www.bailii.org/ew/cases/EWCA/Civ/2008/28.html"}, {"theme": "Custody & time limits", "case": "R (Culley) v Crown Court at Dorchester", "cite": "[2007] EWHC 109 (Admin)", "status": "bailii", "principle": "Bail breach s.7: dealt with within 24h, not merely brought before court (note later contrary view McElkerney).", "when": "Custody clock, reviews and bail decisions — check the statutory authority and record the reasoning.", "url": "https://caselaw.nationalarchives.gov.uk/ewhc/admin/2007/109?query=underhill"}, {"theme": "Custody & time limits", "case": "R (DPP) v Chorley Justices", "cite": "[2002] EWHC 2162 (Admin)", "status": "bailii", "principle": "Doorstep bail condition lawful if necessary, clear, precise, proportionate; applies police bail.", "when": "Custody clock, reviews and bail decisions — check the statutory authority and record the reasoning.", "url": "https://mansfield.bailii.org/ew/cases/EWHC/Admin/2002/2162.html"}, {"theme": "Arrest & search", "case": "Hayes v Chief Constable of Merseyside", "cite": "[2011] EWCA Civ 911", "status": "bailii", "principle": "Arrest necessity: honest belief in s.24(5) reason + objectively reasonable; no duty exclude every alternative.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://beta.bailii.org/ew/cases/EWCA/Civ/2011/911.html"}, {"theme": "Arrest & search", "case": "Parker v Chief Constable of Essex", "cite": "[2018] EWCA Civ 2788", "status": "bailii", "principle": "Arresting officer must personally have reasonable grounds; brief actual officer.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://assets.caselaw.nationalarchives.gov.uk/ewca/civ/2018/2788/ewca_civ_2018_2788.pdf"}, {"theme": "Arrest & search", "case": "R (Roberts) v Commissioner of Police", "cite": "[2015] UKSC 79", "status": "bailii", "principle": "s.60 suspicionless search compatible only with safeguards: recorded authorisation, limits, encounter reasons/record.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://mansfield.bailii.org/uk/cases/UKSC/2015/79.html"}, {"theme": "Arrest & search", "case": "R (Rawlinson & Hunter) v Central Criminal Court", "cite": "[2012] EWHC 2254 (Admin)", "status": "bailii", "principle": "Warrant: judge personally satisfied; full frank disclosure incl adverse material.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://www.bailii.org/ew/cases/EWHC/Admin/2012/2254.html"}, {"theme": "Arrest & search", "case": "R (Chatwani) v NCA", "cite": "[2015] EWHC 1283 (Admin)", "status": "bailii", "principle": "Egregious disregard ss.15-16 can deny any benefit of unlawful search; rare.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://mansfield.bailii.org/ew/cases/EWHC/Admin/2015/1283.html"}, {"theme": "Arrest & search", "case": "R (Faisaltex) v Crown Court at Preston", "cite": "[2008] EWHC 2832 (Admin)", "status": "bailii", "principle": "Computer/disk may be seized as single material if grounds it contains evidence.", "when": "Arrest and search decisions — grounds, necessity and authorisation must be recorded and defensible.", "url": "https://www.bailii.org/ew/cases/EWHC/Admin/2008/2832.html"}, {"theme": "Use of force & Article 2/3", "case": "Ashley v Chief Constable of Sussex", "cite": "[2008] UKHL 25", "status": "bailii", "principle": "Civil battery mistaken self-defence belief must be honest AND reasonable; acquittal ≠ no civil claim.", "when": "Use of force, custody deaths and serious failures — investigation and recording standards.", "url": "https://beta.bailii.org/uk/cases/UKHL/2008/25.html"}, {"theme": "Use of force & Article 2/3", "case": "R (Amin) v Home Secretary", "cite": "[2003] UKHL 51", "status": "bailii", "principle": "Custody death: Article 2 effective investigation, independence, scrutiny, family participation.", "when": "Use of force, custody deaths and serious failures — investigation and recording standards.", "url": "https://www.bailii.org/uk/cases/UKHL/2003/51.html"}, {"theme": "Use of force & Article 2/3", "case": "Commissioner v DSD", "cite": "[2018] UKSC 11", "status": "bailii", "principle": "Article 3 effective investigation; serious operational failures can breach.", "when": "Use of force, custody deaths and serious failures — investigation and recording standards.", "url": "https://mansfield.bailii.org/uk/cases/UKSC/2018/11.html"}, {"theme": "Use of force & Article 2/3", "case": "Savage v South Essex Partnership", "cite": "[2008] UKHL 74", "status": "bailii", "principle": "Known real/immediate suicide risk in custody: reasonable steps Article 2 (analogy).", "when": "Use of force, custody deaths and serious failures — investigation and recording standards.", "url": "https://beta.bailii.org/uk/cases/UKHL/2008/74.html"}, {"theme": "Vulnerable & legal advice", "case": "Ibrahim v United Kingdom", "cite": "[2016] ECHR 750", "status": "bailii", "principle": "Lawyer from first interrogation; delay only exceptional compelling reasons.", "when": "Vulnerable suspects and legal advice — safeguards first, or the evidence is at risk.", "url": "https://www.bailii.org/eu/cases/ECHR/2016/750.html"}, {"theme": "Vulnerable & legal advice", "case": "Stanesby v DPP", "cite": "[2012] EWHC 1320 (Admin)", "status": "bailii", "principle": "Medication/depression triggers vulnerable/AA absent clear evidence dispel; breach ≠ automatic exclusion.", "when": "Vulnerable suspects and legal advice — safeguards first, or the evidence is at risk.", "url": "https://caselaw.nationalarchives.gov.uk/ewhc/admin/2012/1320?from_date=2003-02-02"}, {"theme": "Vulnerable & legal advice", "case": "R v Wilding", "cite": "[2010] EWCA Crim 2799", "status": "bailii", "principle": "Missing AA = s.76(2)(b) anything said/done; hypothetical reliability test.", "when": "Vulnerable suspects and legal advice — safeguards first, or the evidence is at risk.", "url": "https://caselaw.nationalarchives.gov.uk/ewca/crim/2010/2799?query=expert"}, {"theme": "Biometrics & data", "case": "R (GC) v Commissioner", "cite": "[2011] UKSC 21", "status": "bailii", "principle": "Blanket indefinite DNA/fingerprints unconvicted unlawful Article 8 (pre-PoFA regime).", "when": "Fingerprints, DNA, photographs and police data — retention must be lawful and proportionate.", "url": "https://www.bailii.org/uk/cases/UKSC/2011/21.html"}, {"theme": "Biometrics & data", "case": "R (RMC and FJ) v Commissioner", "cite": "[2012] EWHC 1681 (Admin)", "status": "bailii", "principle": "Blanket custody photo retention breached Article 8, esp minors.", "when": "Fingerprints, DNA, photographs and police data — retention must be lawful and proportionate.", "url": "https://beta.bailii.org/ew/cases/EWHC/Admin/2012/1681.html"}, {"theme": "Biometrics & data", "case": "R (Miller) v College of Policing", "cite": "[2021] EWCA Civ 1926", "status": "bailii", "principle": "NCHI perception recording guidance unlawful Article 10, chilling effect, safeguards.", "when": "Fingerprints, DNA, photographs and police data — retention must be lawful and proportionate.", "url": "https://www.bailii.org/ew/cases/EWCA/Civ/2021/1926.html"}, {"theme": "Disclosure & digital", "case": "R v Bater-James", "cite": "[2020] EWCA Crim 790", "status": "bailii", "principle": "No routine complainant phone inspection; reasonable line enquiry, incremental.", "when": "Disclosure and digital material — reasonable lines of enquiry, not fishing expeditions.", "url": "https://www.bailii.org/ew/cases/EWCA/Crim/2020/790.html"}, {"theme": "Disclosure & digital", "case": "R (Nunn) v Chief Constable of Suffolk", "cite": "[2014] UKSC 37", "status": "bailii", "principle": "Post-conviction disclosure limited; safety doubt / real prospect, else CCRC.", "when": "Disclosure and digital material — reasonable lines of enquiry, not fishing expeditions.", "url": "https://www.bailii.org/uk/cases/UKSC/2014/37.html"}, {"theme": "Interview & identification", "case": "R v Compton", "cite": "[2002] EWCA Crim 2835", "status": "bailii", "principle": "s.36 special warning/directions must be correct, ordinary language, recorded.", "when": "Interview warnings, identification procedure and covert material — Code compliance protects the case.", "url": "https://beta.bailii.org/ew/cases/EWCA/Crim/2002/2835.html"}, {"theme": "Interview & identification", "case": "R v Forbes", "cite": "[2000] UKHL 66; [2001] 1 AC 473", "status": "bailii", "principle": "Code D ID procedure mandatory if disputed/consent, even after street ID; breach ≠ automatic exclusion.", "when": "Interview warnings, identification procedure and covert material — Code compliance protects the case.", "url": "https://bruneis.bailii.org/uk/cases/UKHL/2000/66.html"}, {"theme": "Interview & identification", "case": "R v Preddie", "cite": "[2011] EWCA Crim 312", "status": "bailii", "principle": "Code D read as written; breaches need s.78 judgment + jury direction.", "when": "Interview warnings, identification procedure and covert material — Code compliance protects the case.", "url": "https://knyvet.bailii.org/ew/cases/EWCA/Crim/2011/312.html"}, {"theme": "Interview & identification", "case": "R v Mason", "cite": "[2002] EWCA Crim 385", "status": "bailii", "principle": "Covert cell recording breach ≠ automatic exclusion; s.78 fairness.", "when": "Interview warnings, identification procedure and covert material — Code compliance protects the case.", "url": "https://www.bailii.org/ew/cases/EWCA/Crim/2002/385.html"}, {"theme": "Abuse & charging", "case": "R v Looseley", "cite": "[2001] UKHL 53", "status": "bailii", "principle": "Entrapment no defence; stay/s.78 if beyond unexceptional opportunity.", "when": "Abuse of process, entrapment, delay and victim review — charging decisions under challenge.", "url": "https://mansfield.bailii.org/uk/cases/UKHL/2001/53.html"}, {"theme": "Abuse & charging", "case": "AG Reference No 2 of 2001", "cite": "[2003] UKHL 68", "status": "bailii", "principle": "Delay breach ≠ automatic stay if fair trial possible; proportionate remedy.", "when": "Abuse of process, entrapment, delay and victim review — charging decisions under challenge.", "url": "https://beta.bailii.org/uk/cases/UKHL/2003/68.html"}, {"theme": "Abuse & charging", "case": "R (Chaudhry) v DPP", "cite": "[2016] EWHC 2447 (Admin)", "status": "bailii", "principle": "VRR limits lawful; some-not-all suspects exclusion, exceptional discretion.", "when": "Abuse of process, entrapment, delay and victim review — charging decisions under challenge.", "url": "https://beta.bailii.org/ew/cases/EWHC/Admin/2016/2447.html"}];
var AUTHORITIES=[["Arrest, search & entry", "Arrest (necessity test)", "Any constable", "PACE s.24", false], ["Arrest, search & entry", "Stop and search (reasonable grounds)", "Any constable", "PACE s.1; Code A", false], ["Arrest, search & entry", "Search on arrest (person, premises where arrested)", "Any constable", "PACE s.32", false], ["Arrest, search & entry", "Entry to arrest / save life / prevent damage", "Any constable", "PACE s.17", false], ["Arrest, search & entry", "Search of premises occupied/controlled by arrested person", "Inspector or above (written authorisation)", "PACE s.18", false], ["Arrest, search & entry", "Search warrant", "Justice of the peace (magistrate) on application", "PACE s.8", false], ["Arrest, search & entry", "s.60 stop and search (serious violence)", "Inspector or above \u2014 up to 24 hours; Superintendent or above may extend a further 24 hours (48h total)", "CJPOA 1994, s.60; Code A", true], ["Arrest, search & entry", "s.60AA removal of face coverings", "Inspector or above \u2014 up to 24 hours; Superintendent or above may extend a further 24 hours", "CJPOA 1994, s.60AA; Code A", true], ["Arrest, search & entry", "s.47A Terrorism Act stop and search", "Senior police officer (assistant chief constable or above) \u2014 up to 14 days", "Terrorism Act 2000, s.47A", true], ["Arrest, search & entry", "Conditions on public processions", "Senior police officer (most senior present)", "Public Order Act 1986, s.14", false], ["Arrest, search & entry", "Conditions on public assemblies", "Senior police officer (most senior present)", "Public Order Act 1986, s.12", false], ["Arrest, search & entry", "Prohibiting a procession", "Chief officer applies to the council; council orders with Home Secretary consent", "Public Order Act 1986, s.13", false], ["Arrest, search & entry", "Search under Misuse of Drugs Act", "Any constable", "Misuse of Drugs Act 1971, s.23", false], ["Arrest, search & entry", "Firearms \u2014 demand certificate / search", "Any constable", "Firearms Act 1968, s.47", false], ["Detention & custody", "Authorise detention after arrest", "Custody officer (sergeant or above)", "PACE s.37", false], ["Detention & custody", "Detention reviews", "Review officer \u2014 inspector or above, not involved in the investigation", "PACE s.40", false], ["Detention & custody", "Extend detention to 36 hours", "Superintendent or above", "PACE s.42", false], ["Detention & custody", "Warrant of further detention (to 96 hours)", "Magistrates' court", "PACE ss.43\u201344", false], ["Detention & custody", "Delay notifying someone of an arrest", "Superintendent or above", "PACE s.56", true], ["Detention & custody", "Delay access to legal advice", "Superintendent or above", "PACE s.58", true], ["Detention & custody", "Search of a detained person", "Custody officer", "PACE s.54", true], ["Detention & custody", "Intimate search of a detained person", "Inspector or above", "PACE s.55", true], ["Detention & custody", "Release on bail / RUI", "Custody officer", "PACE s.37; s.34(5)", false], ["Detention & custody", "Bail after charge", "Custody officer", "PACE s.38", false], ["Samples, prints & ID", "Fingerprints (without consent, recordable offence)", "Any constable", "PACE s.61", false], ["Samples, prints & ID", "Photographs of a detained person", "Any constable", "PACE s.64A", false], ["Samples, prints & ID", "Intimate samples", "Inspector or above authorisation plus written consent", "PACE s.62", false], ["Samples, prints & ID", "Non-intimate samples without consent", "Inspector or above authorisation, in defined circumstances", "PACE s.63", true], ["Samples, prints & ID", "Identification procedure (identification officer)", "Inspector or above, not involved in the investigation", "PACE Code D 3.11", false], ["Bail", "Street bail", "Any constable", "PACE s.30A", false], ["Bail", "Initial pre-charge bail period (3 months)", "Custody officer", "PACE s.47ZB", false], ["Bail", "Extend pre-charge bail to 6 months", "Inspector or above (conditions A\u2013D)", "PACE s.47ZD", false], ["Bail", "Extend pre-charge bail to 9 months", "Superintendent or above (conditions A\u2013D)", "PACE s.47ZDA", false], ["Bail", "Extend pre-charge bail beyond 9 months", "Magistrates' court (to 12 months ordinarily)", "PACE s.47ZF", false], ["Bail", "Post-charge bail conditions", "Custody officer", "PACE s.47(1A)", false], ["Bail", "Court bail / refusal / conditions", "Magistrates' court / Crown Court", "Bail Act 1976, ss.3\u20134, Sch 1", false], ["Charging, disposals & orders", "Charge a summary-only offence", "Police (custody officer / charging decision-maker)", "DG7 (Nov 2026)", false], ["Charging, disposals & orders", "Charge an either-way offence (guilty plea anticipated)", "Police", "DG7", false], ["Charging, disposals & orders", "Charge an indictable-only offence, or either-way (not-guilty anticipated)", "CPS", "DG7", false], ["Charging, disposals & orders", "Emergency charging", "CPS Direct / police per DG7 \u00a78", "DG7 \u00a78", true], ["Charging, disposals & orders", "Community resolution", "Constable (force policy often requires sergeant approval \u2014 check local policy)", "NPCC guidance; \u00a74.2", true], ["Charging, disposals & orders", "Simple caution", "Custody officer / authorised person (sergeant decision in most forces)", "\u00a74.3", true], ["Charging, disposals & orders", "Conditional caution (summary-only / GAP either-way)", "Police (authorised person)", "CJA 2003, ss.22\u201327; \u00a74.4", true], ["Charging, disposals & orders", "Conditional caution (indictable-only / NGAP either-way)", "CPS", "CJA 2003; \u00a74.4", false], ["Charging, disposals & orders", "Penalty notice for disorder", "Constable", "\u00a74.5", false], ["Charging, disposals & orders", "Criminal Behaviour Order", "Court (magistrates' / Crown) on police or local authority application", "\u00a716.1", false], ["Charging, disposals & orders", "Respect Order", "Court on police or local authority application", "\u00a716.2", false], ["Charging, disposals & orders", "Restraining order", "Court (on conviction or acquittal)", "\u00a716.3", false], ["Charging, disposals & orders", "Non-molestation order", "Family court (applicant, usually the victim)", "\u00a716.4", false], ["Charging, disposals & orders", "DAPN (Domestic Abuse Protection Notice)", "Inspector or above", "Domestic Abuse Act 2021, ss.22\u201327; \u00a716.7", false], ["Charging, disposals & orders", "DAPO (Domestic Abuse Protection Order)", "Court (magistrates' / family / civil / criminal)", "Domestic Abuse Act 2021, ss.28\u201356; \u00a716.7", false], ["Charging, disposals & orders", "DVPN / DVPO", "Superintendent or above then magistrates' court \u2014 transition only to ~25 May 2027", "Crime and Security Act 2010, ss.24-29; \u00a716.8", false], ["Charging, disposals & orders", "Stalking Protection Order", "Court (on application, conviction or acquittal)", "\u00a716.9", false], ["Charging, disposals & orders", "Sexual Harm Prevention Order", "Court", "\u00a716.10", false], ["Command & major incidents", "Declare a major incident", "Any responder; ratified by the Force Incident Manager", "JESIP; APP \u2014 Initial response", false], ["Command & major incidents", "Bronze Commander at a scene", "First supervisor on scene until formally relieved", "JESIP; APP \u2014 Initial response", false], ["Command & major incidents", "Silver / Gold command", "Inspector+ / Superintendent+ (in practice; roles are not rank-specific in doctrine)", "JESIP", false], ["Command & major incidents", "Directed surveillance (RIPA)", "Superintendent or above", "RIPA 2000, s.29", true], ["Command & major incidents", "Intrusive surveillance (RIPA)", "Chief constable + Surveillance Commissioner approval", "RIPA 2000, ss.32, 35", true], ["Command & major incidents", "Use of force", "Any constable (reasonable force, s.117 PACE; common law; Criminal Law Act 1967, s.3)", "PACE s.117; CLA 1967, s.3", false]];
var AUTH_LABEL={police:['POLICE','badge-police'],gap:['POLICE IF GAP','badge-gap'],cps:['CPS','badge-cps']};
/* --- "Am I charging this?" branching decision tree (one question per screen) ---
   True branches: every answer either moves to the next relevant question or ends
   in exactly one terminal outcome. No "Next question" after an outcome.
   Order follows how a supervisor actually thinks: evidence → public interest →
   out-of-court disposal → who charges → interview + file readiness. The Threshold
   Test is a real branch off the evidence question, not a mention. */
var FLOW=[
 {q:'Is there enough evidence for a realistic prospect of conviction?',opt:['Yes — realistic prospect','No — not yet / borderline'],next:[2,1],
  hint:'Full Code Test, evidential stage: can you point to the evidence for each element of the offence? Is it usable in court, reliable — and is there an obvious defence the file has not dealt with?'},
 {q:'Threshold Test: are all five conditions met?',opt:['Yes — all five met','No — at least one fails'],next:['THRESHCHG','BUILD'],
  hint:'1. Reasonable grounds to suspect. 2. Further evidence identifiable — name it — and expected shortly. 3. Serious enough to justify an immediate decision. 4. Substantial grounds to object to bail, even with conditions. 5. In the public interest. If any one fails, the Threshold Test fails.'},
 {q:'Is a prosecution in the public interest?',opt:['Yes — prosecute','No — factors against outweigh it'],next:[3,'NOCHG'],
  hint:'Factors for: seriousness, culpability, the victim\u2019s circumstances and views, community impact, proportionality. Factors against: suspect under 18, minor harm, amends already made, prosecution disproportionate.'},
 {q:'Could this be dealt with out of court instead?',opt:['Yes — qualifies and the offender admits it','No — needs court'],next:['OOCD',4],
  hint:'OOCD only if the offence qualifies, the offender admits it, and it is low-level or a first offence. Check the Out-of-court disposals section.'},
 {q:'Does this offence fall in the police-charge or CPS-charge group?',opt:['Police can charge','CPS must charge'],next:[5,'CPS'],
  hint:'Check the offence card in Offences A–Z — the "who charges" badge tells you. GAP cases go to CPS.'},
 {q:'Has the suspect been interviewed (or is one planned), and is the file complete?',opt:['Yes — interviewed (or straight-charge) and file complete','No — interview or file still outstanding'],next:['POLICE','BUILD'],
  hint:'Most offences need an interview unless straight-charge applies (e.g. retail theft, low-level criminal damage) — record why if there was none. File: points to prove, disclosure, victim/witness care, custody record, MG forms — see the DG7 checklist below.'}];
var FLOW_END={
 THRESHCHG:{t:'Charge now — Threshold Test.',b:'All five conditions are met, so you can charge now — but this is a holding position, not a lower standard. The CPS must apply the Full Code Test as soon as the missing evidence arrives, and if it then fails the charge cannot stand. Flag the file for review the moment the evidence lands, and record your rationale.'},
 BUILD:{t:'Do not charge yet — build the file.',b:'Work the DG7 file-review checklist below: name the missing evidence and when it will arrive; arrange the interview if the offence card says one is needed (or record why there was none); complete the points to prove, disclosure and MG forms. Run through this flow again when the file is ready.'},
 NOCHG:{t:'No charge — prosecution is not in the public interest.',b:'The factors against prosecution outweigh the factors for it. Record your rationale. Consider no further action — or an out-of-court disposal if one fits and the victim\u2019s view supports it (check the OOCD decision tree).'},
 OOCD:{t:'Deal with it out of court.',b:'Check the Out-of-court disposals section: does the offence qualify, does the offender admit it, what is the authorisation level? A simple caution or conditional caution may be right. Record the victim\u2019s view and your rationale.'},
 CPS:{t:'Send it to CPS.',b:'Do not charge this yourself — the offence is in the CPS-charge group. Before you send the file, check the interview is done (or record why not — straight-charge exceptions) and the file is complete (DG7 checklist below).'},
 POLICE:{t:'Charge it — police charge.',b:'You (or an officer of inspector rank or above, depending on the offence) can charge. Make sure the custody record, MG forms and disclosure schedule are complete, and keep a copy of your rationale — the decision log helps if the decision is reviewed later.'}};
var flowStep=0;
var flowRoute=[];   /* [{q, a}] — answers taken on this run, shown on the outcome */
var flowHist=[];    /* question indices visited, for the Back button */
var flowOffence=null; /* the picked offence object, or null for the general tree */
/* --- Tailored tree (v9, 10 Dec 2026: "a bit basic" — the old tree never
   asked what the offence was). Step 0 is an offence picker. When an offence is
   picked, its card facts are shown above the questions and the who-charges
   question answers itself from the card. "Not sure" runs the original generic
   tree unchanged. No new legal claims: every fact comes from the offence card;
   consent is in the card data for the five offences with a DPP-consent requirement (arson, theft, retail theft, both criminal damage
   cards); for all other offences it is shown as "check the statute". --- */
function flowAuthText(o){
  if(o.auth==='police')return 'Police can charge';
  if(o.auth==='cps')return 'CPS must charge';
  return 'Police if GAP, else CPS';
}
function flowFactsHtml(o){
  var flags='';
  if(o.flags.indexOf('statok')>=0)flags+='<span class="flag flag-ok" title="Classification, mode of trial, time limit, maximum sentence and consent checked against the statute and CPS guidance, 10 Dec 2026. Who charges, straight charge and interview position come from CPS DG7.">✓ Checked against statute/CPS guidance — Dec 2026</span>';
  if(o.flags.indexOf('nip')>=0)flags+='<span class="flag" title="Notice of intended prosecution 14-day rule — verify exact wording and the offences it applies to against RTOA 1988 s.1.">Caution: NIP rule — verify</span>';
  if(o.flags.indexOf('cc')>=0)flags+='<span class="flag" title="Conditional-caution position for adult knife offences was not fully verified in the research.">Caution: Conditional caution — verify</span>';
  var authNote=o.auth_note?'<div class="flow-fact-note">'+escHtml(o.auth_note)+'</div>':'';
  return '<div class="flow-facts"><h3>'+escHtml(o.name)+'</h3>'
    +'<p class="flow-facts-statute">'+escHtml(o.statute)+' · '+escHtml(o.cat)+'</p>'
    +'<dl>'
    +'<dt>Who charges</dt><dd><b>'+escHtml(flowAuthText(o))+'</b>'+authNote+'</dd>'
    +'<dt>Mode of trial</dt><dd>'+escHtml(o.cls)+'</dd>'
    +'<dt>Time limit</dt><dd>'+escHtml(o.time)+'</dd>'
    +'<dt>Interview</dt><dd>'+escHtml(o.interview)+'</dd>'
    +'<dt>Straight charge</dt><dd>'+escHtml(o.straight)+'</dd>'
    +'<dt>Max sentence</dt><dd>'+escHtml(o.max)+'</dd>'
    +'<dt>Consent to prosecute</dt><dd>'+(o.consent?escHtml(o.consent):'Not shown in this tool — check the statute')+'</dd>'
    +'</dl>'
    +'<p class="flow-facts-flags">'+flags+'</p>'
    +'<p><button type="button" class="btn secondary" onclick="flowClearPick()">‹ Change offence</button></p></div>';
}
/* Offence-specific lines appended to a terminal outcome. Every line is drawn
   from the picked offence's card data; nothing is invented. At least one line
   is always produced (max sentence as the fallback). */
function flowTailLines(key){
  var o=flowOffence;
  if(!o)return [];
  var lines=[];
  if(o.cls==='Summary'&&o.time.indexOf('6 months')===0){
    lines.push('Summary-only: 6-month time limit from the date of the offence (Magistrates\' Courts Act 1980, s.127) — check the clock before you decide.');
  }else if(o.cls==='Indictable'){
    lines.push('Indictable-only: Crown Court only — no summary trial, and no 6-month time limit.');
  }else if(o.cls==='Varies'){
    lines.push('Mode of trial varies by offence — check the offence card and the statute.');
  }else if(o.time.indexOf('Varies')===0){
    lines.push('Time limit varies — check the statute.');
  }
  if(o.flags.indexOf('nip')>=0){
    lines.push('NIP 14-day rule may apply to this offence — verify against RTOA 1988 s.1.');
  }
  if(key==='POLICE'){
    if(o.auth==='gap')lines.push('GAP route for this offence: '+o.gap);
    if(o.straight.indexOf('Yes')===0)lines.push('Straight charge is available for this offence (police charge in custody).');
    if(o.interview.indexOf('Often charged without interview')===0)lines.push('Postal charge is common for this offence — an interview is not always needed.');
  }
  if(key==='CPS'&&o.auth_note){
    lines.push('Charging note from the offence card: '+o.auth_note);
  }
  if(key==='OOCD'){
    lines.push('Offence card says on out-of-court disposal: '+o.oocd+' — indicative only, for a first-time, low-gravity, admitted case; the individual case decides.');
  }
  if(!lines.length){
    lines.push('Max sentence for this offence: '+o.max+'.');
  }
  return lines;
}
function flowPickOptions(filter){
  var q=norm(filter||'');
  var opts='<option value="">— Choose an offence —</option>';
  opts+='<option value="generic">Not sure / general question</option>';
  OFFENCES.forEach(function(o,i){
    var hay=norm(o.name+' '+o.statute+' '+o.cat);
    if(q&&hay.indexOf(q)<0)return;
    opts+='<option value="'+i+'">'+escHtml(o.name)+'</option>';
  });
  return opts;
}
function flowPickInit(){
  var sel=document.getElementById('flow-pick-select');
  var inp=document.getElementById('flow-pick-filter');
  if(!sel)return;
  sel.innerHTML=flowPickOptions('');
  if(inp)inp.addEventListener('input',function(){
    var cur=sel.value;
    sel.innerHTML=flowPickOptions(inp.value);
    /* keep the current pick visible even if it no longer matches the filter */
    if(cur!==''&&cur!=='generic'&&sel.querySelector('option[value="'+cur+'"]')==null){
      var o=OFFENCES[+cur];
      var opt=document.createElement('option');
      opt.value=cur;opt.textContent=o.name;opt.selected=true;
      sel.insertBefore(opt,sel.options[1]||null);
    }else{sel.value=cur;}
  });
  sel.addEventListener('change',function(){
    flowPickChange(sel.value);
  });
  flowShowIntro();
}
function flowShowIntro(){
  var host=document.getElementById('flow-box');
  if(!host)return;
  host.innerHTML='<div class="flow-box flow-step"><h3>Pick an offence to begin</h3>'
    +'<p class="muted">Choose the offence above and the tree tailors itself — who charges, the time limit and the interview position come from that offence\u2019s card. Or choose \u201cNot sure / general question\u201d for the general tree, which asks the same six questions without offence facts.</p></div>';
}
function flowPickChange(val){
  flowRoute=[];flowHist=[];
  if(val==='generic'){
    flowOffence=null;
    document.getElementById('flow-facts').innerHTML='';
    showFlow(0);
    return;
  }
  if(val===''||val==null){
    flowOffence=null;
    document.getElementById('flow-facts').innerHTML='';
    flowShowIntro();
    return;
  }
  flowOffence=OFFENCES[+val];
  document.getElementById('flow-facts').innerHTML=flowFactsHtml(flowOffence);
  showFlow(0);
}
function flowClearPick(){
  flowOffence=null;flowRoute=[];flowHist=[];
  var sel=document.getElementById('flow-pick-select');
  var inp=document.getElementById('flow-pick-filter');
  if(sel){sel.innerHTML=flowPickOptions('');sel.value='';}
  if(inp)inp.value='';
  document.getElementById('flow-facts').innerHTML='';
  flowShowIntro();
  var pk=document.getElementById('flow-picker');
  if(pk&&pk.scrollIntoView)pk.scrollIntoView({block:'nearest'});
}
function flowStartAgain(){
  flowRoute=[];flowHist=[];showFlow(0);
}
function flowBack(){
  if(!flowHist.length){flowStartAgain();return;}
  flowRoute.pop();
  showFlow(flowHist.pop());
}
function showFlow(i){
  flowStep=i;
  var host=document.getElementById('flow-box');
  if(!host)return;
  if(i>=FLOW.length){return;}
  /* Tailored tree: the who-charges question (index 4) answers itself from the
     picked offence's card. Police → straight to the interview question (the
     auto step is recorded in the route, but not on the Back stack — Back from
     the next question returns to the public-interest question). CPS → straight
     to the "Send it to CPS" outcome. GAP is conditional, so it still asks —
     reworded around whether a guilty plea is anticipated. */
  if(i===4&&flowOffence){
    var o=flowOffence;
    if(o.auth==='police'){
      flowRoute.push({q:'Who charges this offence?',a:'Police can charge — from the offence card (DG7 §4.2).'});
      showFlow(5);
      return;
    }
    if(o.auth==='cps'){
      flowRoute.push({q:'Who charges this offence?',a:'CPS must charge — from the offence card.'+(o.auth_note?' '+o.auth_note:'')});
      showFlowOutcome('CPS');
      return;
    }
    var html='<div class="flow-box flow-step"><h3>Is this a GAP case — guilty plea anticipated?</h3>'
      +'<p class="muted">'+escHtml(o.gap)+'</p><div class="opts">'
      +'<button type="button" class="opt" onclick="flowGapAnswer(true)">Yes — GAP, police can charge</button>'
      +'<button type="button" class="opt" onclick="flowGapAnswer(false)">No — not GAP, send to CPS</button>'
      +'</div>';
    if(flowHist.length){
      html+='<p><button type="button" class="btn secondary" onclick="flowBack()">‹ Back</button></p>';
    }
    html+='</div>';
    host.innerHTML=html;
    return;
  }
  var f=FLOW[i];
  var html='<div class="flow-box flow-step"><h3>'+escHtml(f.q)+'</h3>'
    +'<p class="muted">'+escHtml(f.hint)+'</p><div class="opts">';
  f.opt.forEach(function(o,j){
    html+='<button type="button" class="opt" onclick="flowAnswer('+i+','+j+')">'+escHtml(o)+'</button>';
  });
  html+='</div>';
  if(flowHist.length){
    html+='<p><button type="button" class="btn secondary" onclick="flowBack()">‹ Back</button></p>';
  }
  html+='</div>';
  host.innerHTML=html;
}
function flowGapAnswer(isGap){
  var o=flowOffence;
  flowRoute.push({q:'Is this a GAP case — guilty plea anticipated?',a:isGap?'Yes — GAP, police can charge':'No — not GAP, send to CPS'});
  if(isGap){
    flowHist.push(4);
    showFlow(5);
  }else{
    showFlowOutcome('CPS');
  }
}
function showFlowOutcome(key){
  var host=document.getElementById('flow-box');
  if(!host)return;
  var end=FLOW_END[key];
  var html='<div class="flow-box flow-step"><h3>Outcome</h3>'
    +'<div class="flow-route"><p><b>Your route:</b></p><ol class="flow-list">';
  if(flowOffence){
    html+='<li><b>Offence:</b> '+escHtml(flowOffence.name)+' — '+escHtml(flowOffence.statute)+'</li>';
  }
  flowRoute.forEach(function(step){
    html+='<li><b>'+escHtml(step.q)+'</b><br>'+escHtml(step.a)+'</li>';
  });
  html+='</ol></div>'
    +'<div class="flow-result"><h3>'+escHtml(end.t)+'</h3><p>'+escHtml(end.b)+'</p>';
  var tails=flowTailLines(key);
  if(tails.length){
    html+='<p class="flow-tail"><b>For this offence:</b></p><ul class="flow-tail-list">';
    tails.forEach(function(t){html+='<li>'+escHtml(t)+'</li>';});
    html+='</ul>';
  }
  html+='</div>'
    +'<button type="button" class="btn" onclick="flowStartAgain()">Start again</button>'
    +'<button type="button" class="btn secondary" onclick="flowBack()">‹ Back</button></div>';
  host.innerHTML=html;
}
function flowAnswer(i,j){
  var f=FLOW[i],n=f.next[j];
  var host=document.getElementById('flow-box');
  flowRoute.push({q:f.q,a:f.opt[j]});
  if(typeof n==='number'){
    flowHist.push(i);
    showFlow(n);
    return;
  }
  showFlowOutcome(n);
}
/* --- OOCD decision tree (v10, 10 Dec 2026: replace the 3-question
   helper with a proper decision tree). Branches follow the order a
   supervisor actually decides: adult? evidence? eligibility? admission?
   seriousness? history? victim? which disposal? Every leaf states the
   conditions and who authorises it, sourced from the disposals table
   above and the per-offence OOCD positions. The two-tier framework
   (Diversionary / Community Caution) is NOT in force and has no live
   branch — it is shown greyed out in the static tree above. --- */
var OOCD=[
 {q:'1. Is the suspect 18 or over?',opt:['Yes — adult (18+)','No — under 18'],next:[1,'YOUTH'],
  hint:'Adult disposals only apply to suspects aged 18 or over. Under-18s take the youth route.'},
 {q:'2. Is there sufficient evidence for a realistic prospect of conviction?',opt:['Yes — the evidential stage is met','No — not enough evidence'],next:[2,'NFA'],
  hint:'Apply the Full Code Test evidential stage first. If it is not met, there is no disposal and no prosecution.'},
 {q:'3. What does the eligibility table say about this offence?',opt:['Indicative OOCD option','Unlikely','None — prosecute'],next:[3,3,'CHARGE'],
  hint:'Check the “Offences eligible” table above. “Unlikely” means the bar is high — only low gravity or exceptional circumstances will do. Careless driving and speeding have driver retraining / speed awareness alternatives.'},
 {q:'4. Has the suspect admitted the offence?',opt:['Yes — admitted','No — no admission'],next:[5,4],
  hint:'An admission is required for a community resolution, a simple caution and a conditional caution. A PND does not need one.'},
 {q:'4a. No admission — is it a PND offence or cannabis possession?',opt:['Yes — a specified PND offence','Yes — cannabis possession (personal use)','No — neither'],next:['PND','CANNABIS','NOADM'],
  hint:'PNDs need no admission. Cannabis possession follows the three-stage escalation. Anything else needs an admission for a caution or community resolution.'},
 {q:'5. Does the seriousness point to court?',opt:['No — low-level, low harm','Yes — serious factors'],next:[6,'CHARGE'],
  hint:'Weapon, hate element, domestic abuse context, vulnerable victim, breach of an order, high harm or value, or an indictable-only offence all point to court. Intimate-partner domestic abuse: OOCDs almost never appropriate.'},
 {q:'6. Has the suspect been convicted of, or cautioned for, a similar offence in the last two years?',opt:['No','Yes'],next:[7,'SIMBAR'],
  hint:'No simple caution if convicted of or cautioned for a similar offence in the previous two years, except in exceptional circumstances.'},
 {q:'7. Have the victim’s views been obtained — and what do they say?',opt:['Victim agrees to an out-of-court disposal','Victim wants court / opposes a disposal','Victim’s views not yet obtained'],next:[8,'CHARGE','GETVIEWS'],
  hint:'A conditional caution requires the victim’s views to be obtained. Community resolution needs the victim’s agreement. If the victim opposes a disposal, that points to court.'},
 {q:'8. Which disposal fits the case?',opt:['Community resolution','Simple caution','Conditional caution','Penalty Notice for Disorder','Cannabis / khat warning'],next:['CR','SC','CC','PND','CANNABIS'],
  hint:'Match the disposal to the case, not the other way round. Each outcome states the conditions and who authorises it.'}];
var OOCD_END={
 YOUTH:{t:'Youth route — not an adult disposal.',b:'For children and young people (under 18): Youth Caution (Crime and Disorder Act 1998, s.66ZA) or Youth Conditional Caution (ss.66A–66G) only. A youth caution is given in the presence of an appropriate adult and the young person is referred to a Youth Offending Team; for a Youth Conditional Caution the YOT must be consulted. No other caution may be given to a child or young person. Use the NPCC Child Gravity Matrix.'},
 NFA:{t:'No disposal — no further action.',b:'The Full Code Test evidential stage is not met, so there is no disposal and no prosecution. Record the rationale and tell the victim they can ask for a review (Victims’ Right to Review). A later prosecution is still possible if new evidence comes to light.'},
 CHARGE:{t:'Charge — this needs a court disposal.',b:'Complete the file and send for a charging decision — police or CPS as the offence card states (DG7 §4.2–§4.3), labelled GAP or NGAP. If the suspect is in custody and the PACE clock is running, use the “Am I charging this?” flow.'},
 NOADM:{t:'No admission — no caution or community resolution.',b:'Without an admission, a caution, conditional caution or community resolution is not available. The case needs a charging decision or no further action — unless it is a PND offence or cannabis possession (go back a step). Record the position.'},
 PND:{t:'Penalty Notice for Disorder.',b:'Criminal Justice and Police Act 2001, Part 4 — 29 specified penalty offences. £90 upper tier / £60 lower tier. 18+ only. No admission required. 21 days to pay or request a court hearing; unpaid, a registered fine of 1.5× the penalty applies. Includes drunk and disorderly, s.5 Public Order Act 1986, criminal damage ≤ £300, retail theft ≤ £100 (once only) and cannabis possession (once only). Authorised by the issuing officer. If the suspect asks for a hearing or does not pay, the case goes to court.'},
 CANNABIS:{t:'Cannabis / khat warning — three-stage escalation.',b:'College of Policing APP (updated 7 May 2026): first possession offence → warning (adults 18+, personal use, no aggravating factors, only one ever); second → PND; third → arrest. Authorised by the issuing officer. If aggravating factors are present the warning is not available — consider charge.'},
 SIMBAR:{t:'Simple caution is barred — consider a conditional caution or charge.',b:'No simple caution if convicted of or cautioned for a similar offence in the previous two years, except in exceptional circumstances. A conditional caution may still be possible — check the conditions, the authorisation (police officer not below sergeant) and the victim’s views. If conditions will not address the offending, charge. Record the rationale.'},
 GETVIEWS:{t:'Stop — get the victim’s views first.',b:'A conditional caution requires the victim’s views to be obtained, and community resolution needs the victim’s agreement. Do not decide until you have them — come back to this step once you have.'},
 CR:{t:'Community resolution.',b:'Lowest disposal, non-statutory (NPCC guidance v1.2, Sep 2022 — check whether a v1.3 has been issued). Conditions: case capable of proof; offender identified; offender accepts responsibility / admits guilt. Not for indictable-only offences; not for intimate-partner domestic abuse. Hate crime and non-intimate domestic abuse only in exceptional circumstances with Inspector’s authority. Sergeant-equivalent supervisory guidance if previous offences in the last 12 months. Record the victim’s agreement and the rationale. If the offender does not comply, reconsider charge.'},
 SC:{t:'Simple caution.',b:'Non-statutory, restricted by Criminal Justice and Courts Act 2015, s.17. Conditions: admission; sufficient evidence; no conviction or caution for a similar offence in the previous two years (except exceptional circumstances). Indictable-only: no simple caution except in exceptional circumstances (Superintendent + DPP consent, DCCP approval). Specified either-way offences (weapons, child sex offences, Class A supply etc.): no simple caution except in exceptional circumstances (Inspector or above). Police-only decision — no CPS reference needed unless the charging decision itself must be referred. Record the rationale.'},
 CC:{t:'Conditional caution.',b:'Criminal Justice Act 2003, ss.22–27. Conditions attached must be appropriate, proportionate and achievable. Requires: sufficient evidence for a realistic prospect of conviction; admission; public interest in a caution rather than prosecution; victim views obtained. Indictable-only only in exceptional circumstances (CPS decision, DCCP approval). Domestic abuse: unlikely ever appropriate in intimate-partner cases. Hate crime: generally inappropriate (CPS/DCCP authority). Authorised by a police officer not below sergeant — from 1 August 2024 all forces can authorise lower-level cases where the victim is standard risk and the case meets the draft Code pre-conditions. If the offender fails to comply with the conditions, charge the original offence.'}};
var oocdRoute=[],oocdHist=[];
function showOocd(i){
  var host=document.getElementById('oocd-box');
  if(!host)return;
  if(i>=OOCD.length){return;}
  var f=OOCD[i];
  var html='<div class="flow-box flow-step"><h3>'+escHtml(f.q)+'</h3>'
    +'<p class="muted">'+escHtml(f.hint)+'</p><div class="opts">';
  f.opt.forEach(function(o,j){
    html+='<button type="button" class="opt" onclick="oocdAnswer('+i+','+j+')">'+escHtml(o)+'</button>';
  });
  html+='</div></div>';
  host.innerHTML=html;
}
function oocdAnswer(i,j){
  var f=OOCD[i],n=f.next[j];
  oocdRoute.push({q:f.q,a:f.opt[j]});
  if(typeof n==='number'){
    oocdHist.push(i);
    showOocd(n);
    return;
  }
  showOocdOutcome(n);
}
function showOocdOutcome(key){
  var host=document.getElementById('oocd-box');
  if(!host)return;
  var end=OOCD_END[key];
  var html='<div class="flow-box flow-step"><h3>Outcome</h3>'
    +'<div class="flow-route"><p><b>Your route:</b></p><ol class="flow-list">';
  oocdRoute.forEach(function(step){
    /* Questions carry their stage number ("1. Is the suspect…"); the
       ordered list adds its own, so strip the stage number here to avoid
       "1. 1. Is the suspect…". The question headings keep their numbers. */
    html+='<li><b>'+escHtml(step.q.replace(/^\d+[a-z]?\.\s*/,''))+'</b><br>'+escHtml(step.a)+'</li>';
  });
  html+='</ol></div>'
    +'<div class="flow-result"><h3>'+escHtml(end.t)+'</h3><p>'+escHtml(end.b)+'</p></div>'
    +'<button type="button" class="btn" onclick="oocdStart()">Start again</button>'
    +'<button type="button" class="btn secondary" onclick="oocdBack()">‹ Back</button></div>';
  host.innerHTML=html;
}
function oocdStart(){
  oocdRoute=[];oocdHist=[];
  showOocd(0);
}
function oocdBack(){
  if(!oocdHist.length){oocdStart();return;}
  oocdRoute.pop();
  showOocd(oocdHist.pop());
}
/* --- DG7 checklist --- */
function wireChecklist(){
  document.querySelectorAll('#sec-charging .check-item input[type=checkbox]').forEach(function(cb){
    cb.addEventListener('change',function(){
      cb.closest('.check-item').classList.toggle('done',cb.checked);
    });
  });
}
function copyChecklist(){
  var lines=[];
  document.querySelectorAll('#sec-charging .check-item').forEach(function(item){
    var cb=item.querySelector('input[type=checkbox]');
    var label=item.querySelector('label');
    lines.push((cb&&cb.checked?'[x] ':'[ ] ')+(label?label.textContent.trim():''));
    var ta=item.querySelector('textarea.rationale');
    if(ta&&ta.value.trim()){lines.push('    Rationale: '+ta.value.trim());}
  });
  var text=lines.join('\n');
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(text).then(function(){alert('Checklist copied.');},
      function(){fallbackCopy(text);});
  }else{fallbackCopy(text);}
}
function fallbackCopy(text){
  var ta=document.createElement('textarea');
  ta.value=text;document.body.appendChild(ta);ta.select();
  try{document.execCommand('copy');alert('Checklist copied.');}
  catch(e){alert('Copy failed — select the checklist text manually.');}
  document.body.removeChild(ta);
}
/* --- Navigation: hub <-> sections (v5: sections are normal scrolling pages) --- */
var SECTIONS=[{"key": "offences", "anchor": "offences", "title": "Offences A–Z", "blurb": "Who charges, interview, disposal — plus max/min sentence & guideline.", "kw": "offence charge theft ABH cannabis assault burglary robbery fraud drugs weapons driving sexual CBO criminal behaviour order breach"}, {"key": "flow", "anchor": "flow", "title": "Am I charging this?", "blurb": "Branching tree — one clear outcome.", "kw": "charging decision flow CPS refer police charge NFA"}, {"key": "charging", "anchor": "checklist", "title": "Full Code vs Threshold", "blurb": "The two tests, plus the DG7 checklist.", "kw": "full code threshold test checklist file review DG7 evidential public interest disclosure"}, {"key": "crime-reviews", "anchor": "crime-reviews", "title": "Supervisor Crime Reviews", "blurb": "Decision-log template, OIC questions, DG7 Annex 1 file checklist and example reviews.", "kw": "supervisor crime review decision log OIC questions file review checklist DG7 annex 1 example NFA charge domestic abuse s.39A"}, {"key": "oocd", "anchor": "oocd", "title": "Out-of-court disposals", "blurb": "Instead of charge — what you can use.", "kw": "disposal caution community resolution PND cannabis warning conditional caution two-tier decision tree"}, {"key": "sentencing", "anchor": "sentencing", "title": "Sentencing, simplified", "blurb": "Categories, starting points, guilty-plea discount, suspended sentences and time actually served.", "kw": "sentencing sentence guideline category starting point range culpability harm aggravating mitigating guilty plea discount one third totality suspended community order fine bands custody threshold magistrates crown minimum time served release licence recall remand ABH"}, {"key": "orders", "anchor": "orders", "title": "Orders", "blurb": "Who applies, the test, breach.", "kw": "order CBO respect DAPO DAPN DVPO restraining non-molestation occupation SPO SHPO SRO VOO SVRO 24 hours court clock practicable gang youth housing injunction"}, {"key": "id", "anchor": "id-procedures", "title": "ID procedures", "blurb": "Video ID, parade, Turnbull.", "kw": "identification video ID parade group confrontation Turnbull ADVOKATE Code D witness"}, {"key": "bail", "anchor": "bail", "title": "The Bail Act, simplified", "blurb": "The 3/6/9-month ladder, RUI.", "kw": "bail RUI custody officer court bail conditions breach surrender 28 days"}, {"key": "custody", "anchor": "custody", "title": "Custody & PACE", "blurb": "24 / 36 / 96 hours, red & green.", "kw": "custody PACE clock detention superintendent magistrates emergency charging red green"}, {"key": "custody-handbook", "anchor": "custody-handbook", "title": "Custody Officer's Handbook", "blurb": "Necessity, reviews, extensions, disputes, meals, solicitors, appropriate adults, breaches.", "kw": "custody officer handbook necessity arrest detain inspector review extension dispute bail RUI release refuse detention voluntary interview meals solicitor appropriate adult closure escalation"}, {"key": "roads", "anchor": "roads", "title": "Traffic & Roads Policing", "blurb": "VIN locations, fatal RTC first hour, roadside cards, FPN, seizure, ANPR, DVLA, trailer, HGV, load — CJS codes beside offences.", "kw": "traffic roads policing VIN locations fatal RTC collision FLO family liaison coroner IOPC roadside breath test drug wipe FIT impairment specimen drink drug drive MG DD FPN fixed penalty phone seat belt careless points seizure seize 165A section 59 recovery pound ANPR cloned clone ringer V5C DVLA licence category MOT tax SORN keeper insurance foreign licence trailer towing MAM breakaway mirrors HGV PSV tachograph driver card CPC drivers hours operator licence PG9 prohibition speed limiter plating insecure load overload abnormal load STGO ADR dangerous goods Sur-Ron Talaria e-bike e-scooter quick checks tyres tint plates lights supervisor"}, {"key": "cjs-codes", "anchor": "cjs-codes", "title": "CJS codes search", "blurb": "Find the charge-sheet code by offence, statute or code — 1,558 verified codes.", "kw": "CJS codes offence code charge sheet RT88584 drink drive seat belt phone careless seizure ANPR"}, {"key": "bronze", "anchor": "bronze", "title": "Bronze & golden hour", "blurb": "Golden hour, METHANE, JESIP.", "kw": "bronze command golden hour major incident METHANE JESIP cordon scene log SERM"}, {"key": "authorities", "anchor": "authorities", "title": "Who authorises what", "blurb": "Every power, who authorises it.", "kw": "authorises authority inspector superintendent s.60 sample search arrest warrant"}, {"key": "ndm", "anchor": "ndm", "title": "National Decision Model", "blurb": "NDM wheel, five stages in full, use of force and MG11 checklist.", "kw": "NDM national decision model CIAPOAR gather information intelligence assess threat risk powers policy options contingencies take action review code of ethics use of force MG11 statement rationale PLAN"}, {"key": "cases", "anchor": "caselaw", "title": "Case law", "blurb": "57 cases, one line each.", "kw": "case law Turnbull Forbes disclosure confession Galbraith Killick Jogee HART custody arrest search Hays Hayes Roberts Hookway Amin DSD Ibrahim Miller Bater-James Looseley"}, {"key": "hocr", "anchor": "hocr", "title": "Counting Rules (HOCR)", "blurb": "Outcomes 1–22, cancellations.", "kw": "counting rules HOCR recording outcome no-crime cancellation NCRS principal crime"}, {"key": "leadership", "anchor": "leadership", "title": "Newly promoted sergeants", "blurb": "30 tips for new sergeants.", "kw": "leadership promoted peers micromanaging accountability welfare burnout first 30 days"}, {"key": "changed", "anchor": "changes", "title": "What's changed & sources", "blurb": "Recent changes + sources.", "kw": "changed legislation watch pending DG7 Respect Order DAPO sources disclaimer"}, {"key": "case-files", "anchor": "case-files", "title": "Case files & MG forms", "blurb": "Which file, which MG forms.", "kw": "case file MG forms MG3 MG5 MG6 MG8 SDC disclosure breach bail National File Standard NFS charging decision GAP NGAP CPS"}, {"key": "police-regulations", "anchor": "police-regulations", "title": "Police Regulations", "blurb": "108 verified entries — exact regulation, determination or circular, with source.", "kw": "police regulations determination annex PNB negotiating board circular Home Office circular rest day refreshment TOIL overtime sick pay maternity annual leave vetting conduct performance business interest second job"}, {"key": "misconduct", "anchor": "misconduct", "title": "Misconduct & supervisor duties", "blurb": "33 entries — standards, severity, suspension, hearings.", "kw": "misconduct gross misconduct conduct regulations standards severity suspension reflective practice barred list PSD IOPC hearing meeting dismissal supervisor"}, {"key": "return-to-work", "anchor": "return-to-work", "title": "Return to work & attendance", "blurb": "29 entries — fit notes, phased return, limited duties, sick pay.", "kw": "return to work sickness absence fit note phased limited duties adjusted duties sick pay attendance triggers UAP occupational health supervisor"}, {"key": "about", "anchor": "about", "title": "About this guide", "blurb": "What this tool is, the one-minute summary and the disclaimer.", "kw": "about disclaimer guide accuracy summary DG7"}];
var ANCHOR_SECTION={"az": "az", "cat-custody": "cat-custody", "cat-charging": "cat-charging", "cat-orders": "cat-charging", "cat-incident": "cat-incident", "cat-reference": "cat-reference", "cat-people": "cat-people", "offences": "offences", "flow": "flow", "checklist": "charging", "oocd": "oocd", "sentencing": "sentencing", "orders": "orders", "id-procedures": "id", "bail": "bail", "custody": "custody", "custody-handbook": "custody-handbook", "bronze": "bronze", "authorities": "authorities", "ndm": "ndm", "ndm-wheel": "ndm", "ndm-centre": "ndm", "ndm-stages": "ndm", "ndm-stage-1": "ndm", "ndm-stage-2": "ndm", "ndm-stage-3": "ndm", "ndm-stage-4": "ndm", "ndm-stage-5": "ndm", "ndm-force": "ndm", "ndm-recording": "ndm", "ndm-mg11": "ndm", "ndm-sources": "ndm", "caselaw": "cases", "hocr": "hocr", "leadership": "leadership", "changes": "changed", "case-files": "case-files", "roads": "roads", "cjs": "cjs-codes", "cjs-codes": "cjs-codes", "police-regulations": "police-regulations", "misconduct": "misconduct", "return-to-work": "return-to-work", "about": "about", "tests": "charging", "crime-reviews": "crime-reviews", "legislation-watch": "changed", "sources": "changed", "disclaimer": "about", "custody-breaks": "custody-handbook", "custody-regs": "custody-handbook", "custody-handover": "custody-handbook", "custody-extensions-process": "custody-handbook", "custody-review-disagreement": "custody-handbook", "custody-superintendent-escalation": "custody-handbook", "custody-solicitor-change": "custody-handbook", "custody-temporary-closure": "custody-handbook", "custody-s31": "custody-handbook", "custody-refused-detention": "custody-handbook", "custody-immigration": "custody-handbook", "custody-aa-authorisations": "custody-handbook", "custody-clothing-samples-force": "custody-handbook", "custody-warrants": "custody-handbook", "custody-dapo-interview": "custody-handbook", "custody-interview-matrix": "custody-handbook", "custody-interview-orders": "custody-handbook", "custody-interview-bail": "custody-handbook", "custody-interview-domestic": "custody-handbook", "custody-interview-weapons": "custody-handbook", "custody-interview-driving": "custody-handbook", "custody-interview-violence": "custody-handbook", "aa": "custody-handbook", "vin-details": "roads", "panel-roadside": "roads", "panel-fpn": "roads", "panel-quickchecks": "roads", "panel-seizure": "roads", "panel-anpr": "roads", "panel-dvla": "roads", "panel-collisions": "roads", "panel-mgdd": "roads", "panel-drinkdrug": "roads", "panel-surron": "roads", "panel-trailer": "roads", "panel-hgv": "roads", "panel-load": "roads", "panel-fatalrtc": "roads", "panel-casefile": "roads", "panel-supervisor": "roads", "vin-locations-v4": "roads", "surron-ebikes": "roads", "traffic-helps-v4": "roads"};
function sectionByKey(key){
  for(var i=0;i<SECTIONS.length;i++){if(SECTIONS[i].key===key)return SECTIONS[i];}
  return null;
}
function scrollToEl(el){
  if(!el)return;
  var nav=document.querySelector('nav.sticky');
  var off=(nav?nav.offsetHeight:64)+12;
  var y=el.getBoundingClientRect().top+window.scrollY-off;
  window.scrollTo({top:Math.max(0,y),behavior:'instant'});
}
function openSection(key,anchor){
  if(key==='cat-orders')key='cat-charging';
  if(anchor==='cjs')anchor='cjs-codes';
  var sec=document.getElementById('sec-'+key);
  if(!sec)return;
  if(key!=='offences'&&detailMode.offences!==null)exitDetail('offences',true);
  if(key!=='cases'&&detailMode.cases!==null)exitDetail('cases',true);
  document.getElementById('hub-view').classList.remove('active');
  document.querySelectorAll('.tool-section').forEach(function(s){s.classList.remove('active');});
  sec.classList.add('active');
  document.body.dataset.view=key;
  var meta=sectionByKey(key);
  try{history.replaceState(null,'','#'+(anchor||(meta?meta.anchor:key)));}catch(e){}
  window.scrollTo(0,0);
  if(anchor){
    // A tile tap / deep link to the section itself lands at the top of the
    // section (back button + breadcrumb + heading all visible). Only scroll
    // for a sub-anchor inside the section, and land it below the sticky nav.
    var ownAnchor=meta?meta.anchor:key;
    if(anchor!==ownAnchor){
      var el=document.getElementById(anchor);
      if(key==='roads'&&el&&el.tagName==='DETAILS'&&window.openTrafficPanel){setTimeout(function(){openTrafficPanel(anchor);},40);return;}
      if(el){var cv=el.closest('.cv-sec');if(cv){cv.style.display='';cv.classList.add('open');var bd3=cv.querySelector('.cv-acc-body');if(bd3)bd3.hidden=false;var hb=cv.querySelector('.cv-acc-head');if(hb)hb.setAttribute('aria-expanded','true');}setTimeout(function(){scrollToEl(el);},30);}
    }
  }
}
function showHub(){
  if(detailMode.offences!==null)exitDetail('offences',true);
  if(detailMode.cases!==null)exitDetail('cases',true);
  document.querySelectorAll('.tool-section').forEach(function(s){s.classList.remove('active');});
  document.getElementById('hub-view').classList.add('active');
  document.body.dataset.view='hub';
  try{history.replaceState(null,'',location.pathname+location.search);}catch(e){}
  window.scrollTo(0,0);
}
document.addEventListener('click',function(e){
  var a=e.target.closest('a[href^="#"]');
  if(!a)return;
  var id=a.getAttribute('href').slice(1);
  if(!id||!ANCHOR_SECTION[id])return;
  e.preventDefault();
  openSection(ANCHOR_SECTION[id],id);
});
window.addEventListener('hashchange',function(){
  var id=(location.hash||'').slice(1);
  if(id&&ANCHOR_SECTION[id])openSection(ANCHOR_SECTION[id],id);
});
/* --- Offences list --- */
var offState={q:'',cat:'',auth:''};
var caseState={q:'',theme:''};
var authState={q:'',cat:''};
var detailMode={offences:null,cases:null};
function flagHtml(flags){
  if(!flags||!flags.length)return '';
  // Same human-readable labels as the list cards — never render the raw
  // data slugs ("statok", "nip", "cc", "sent") into the page.
  var map={
    'statok':'<span class="flag flag-ok" title="Classification, mode of trial, time limit, maximum sentence and consent checked against the statute and CPS guidance, 10 Dec 2026. Who charges, straight charge and interview position come from CPS DG7.">✓ Checked against statute/CPS guidance — Dec 2026</span>',
    'verified2026':'<span class="flag flag-ok" title="Checked 16 Dec 2026 against Sentencing Act 2020 s.339 (legislation.gov.uk), CPS Criminal Behaviour Orders guidance, DG7 Division of Charging Responsibility and the Sentencing Council breach guideline.">✓ Checked against legislation, CPS & DG7 — 16 Dec 2026</span>',
    'nip':'<span class="flag" title="Notice of intended prosecution 14-day rule — verify exact wording and the offences it applies to against RTOA 1988 s.1.">Caution: NIP rule — verify</span>',
    'cc':'<span class="flag" title="Conditional-caution position for adult knife offences was not fully verified in the research.">Caution: Conditional caution — verify</span>',
    'sent':'<span class="flag" title="Maximum sentence or Sentencing Council guideline for this offence could not be verified from a primary source — verify before relying on this.">Caution: Sentencing info — verify</span>'
  };
  return flags.map(function(f){
    return map[f]||'<span class="flag">'+escHtml(f)+'</span>';
  }).join(' ');
}
function filteredOffences(){
  var q=norm(offState.q);
  return OFFENCES.map(function(o,i){return {o:o,i:i};}).filter(function(x){
    var o=x.o;
    if(q&&norm(o.name+' '+o.statute+' '+o.cat+' '+(o.clock||'')+' '+(o.cps||'')+' '+(o.aka||'')).indexOf(q)<0)return false;
    if(offState.cat&&o.cat!==offState.cat)return false;
    if(offState.auth&&o.auth!==offState.auth)return false;
    return true;
  });
}
function offenceCard(o,i){
  var lab=AUTH_LABEL[o.auth];
  return '<button type="button" class="list-card" onclick="openOffenceDetail('+i+')">'
    +'<h3>'+escHtml(o.name)+'</h3>'
    +'<div class="meta">'+escHtml(o.statute)+' · '+escHtml(o.cls)+' · Max: '+escHtml(o.max)+'</div>'
    +'<div class="badges"><span class="badge '+lab[1]+'">'+lab[0]+'</span>'
    +'<span class="cat-tag">'+escHtml(o.cat)+'</span>'
    +(o.flags&&o.flags.indexOf('statok')>=0?'<span class="badge badge-verified">✓ Statute/CPS checked 10 Dec 2026</span>':'')
    +(o.flags&&o.flags.indexOf('verified2026')>=0?'<span class="badge badge-verified">✓ Legislation/CPS/DG7 checked 16 Dec 2026</span>':'')
    +(o.flags&&o.flags.some(function(f){return f!=='statok'&&f!=='verified2026';})?'<span class="badge badge-tocheck">Caution — verify</span>':'')
    +'</div></button>';
}
function renderOffenceList(){
  var host=document.getElementById('offence-list');
  if(!host)return;
  var res=filteredOffences();
  document.getElementById('offence-count').textContent=res.length+' of '+OFFENCES.length+' offences';
  host.innerHTML=res.length?res.map(function(x){return offenceCard(x.o,x.i);}).join(''):
    '<div class="empty">No offences match. Try a different search or clear the filters.</div>';
}
function setAuthChip(btn){
  document.querySelectorAll('#sec-offences .chip').forEach(function(c){c.classList.remove('on');});
  btn.classList.add('on');
  offState.auth=btn.getAttribute('data-auth')||'';
  filterOffences();
}
function filterOffences(){
  if(detailMode.offences!==null)exitDetail('offences',true);
  offState.q=document.getElementById('offence-search').value;
  offState.cat=document.getElementById('offence-cat').value;
  renderOffenceList();
}
/* --- Cases list --- */
function filteredCases(){
  var q=norm(caseState.q);
  return CASES.map(function(c,i){return {c:c,i:i};}).filter(function(x){
    var c=x.c;
    if(q&&norm(c.case+' '+c.cite+' '+c.theme+' '+c.principle).indexOf(q)<0)return false;
    if(caseState.theme&&c.theme!==caseState.theme)return false;
    return true;
  });
}
function caseCard(c,i){
  var badge=c.status==='bailii'
    ?'<span class="badge badge-verified">✓ Checked against BAILII / National Archives</span>'
    :'<span class="badge badge-tocheck">Caution: Not held on BAILII — verify elsewhere</span>';
  return '<button type="button" class="list-card" onclick="openCaseDetail('+i+')">'
    +'<h3>'+escHtml(c.case)+'</h3>'
    +'<div class="meta">'+escHtml(c.cite)+'</div>'
    +'<div class="badges"><span class="cat-tag">'+escHtml(c.theme)+'</span>'+badge+'</div></button>';
}
function renderCaseList(){
  var host=document.getElementById('case-list');
  if(!host)return;
  var res=filteredCases();
  document.getElementById('case-count').textContent=res.length+' of '+CASES.length+' cases';
  host.innerHTML=res.length?res.map(function(x){return caseCard(x.c,x.i);}).join(''):
    '<div class="empty">No cases match. Try a different search or clear the filter.</div>';
}
function filterCases(){
  if(detailMode.cases!==null)exitDetail('cases',true);
  caseState.q=document.getElementById('case-search').value;
  caseState.theme=document.getElementById('case-theme').value;
  renderCaseList();
}
/* --- Authorities list --- */
function filteredAuthorities(){
  var q=norm(authState.q);
  return AUTHORITIES.filter(function(a){
    if(q&&norm(a[0]+' '+a[1]+' '+a[2]+' '+a[3]).indexOf(q)<0)return false;
    if(authState.cat&&a[0]!==authState.cat)return false;
    return true;
  });
}
function renderAuthList(){
  var host=document.getElementById('auth-list');
  if(!host)return;
  var res=filteredAuthorities();
  document.getElementById('auth-count').textContent=res.length+' of '+AUTHORITIES.length+' powers';
  if(!res.length){
    host.innerHTML='<div class="empty">No powers match. Try a different search or clear the filter.</div>';
    return;
  }
  host.innerHTML='<table class="responsive"><thead><tr><th>Power</th><th>Who authorises</th><th>Source</th></tr></thead><tbody>'
    +res.map(function(a){
      return '<tr><td data-label="Power"><b>'+escHtml(a[1])+'</b>'
        +(a[4]?' <span class="flag">Caution — verify before relying on this</span>':'')+'</td>'
        +'<td data-label="Who authorises">'+escHtml(a[2])+'</td>'
        +'<td data-label="Source">'+escHtml(a[3])+'</td></tr>';
    }).join('')+'</tbody></table>';
}
function filterAuthorities(){
  authState.q=document.getElementById('auth-search').value;
  authState.cat=document.getElementById('auth-cat').value;
  renderAuthList();
}
/* --- Detail views (rendered inline in the list container; Back returns to the list) --- */
function detailField(label,value){
  return '<div class="detail-field"><p class="flabel">'+escHtml(label)+'</p><p>'+escHtml(value)+'</p></div>';
}
function offenceDetailHtml(idx){
  var o=OFFENCES[idx];
  var lab=AUTH_LABEL[o.auth];
  var html='<div class="detail-head"><h2>'+escHtml(o.name)+'</h2>'
    +'<p class="muted">'+escHtml(o.statute)+'</p>'
    +'<div class="badges"><span class="badge '+lab[1]+'">'+lab[0]+'</span>'
    +'<span class="cat-tag">'+escHtml(o.cat)+'</span><span class="who">'+escHtml(o.cls)+'</span></div>'
    +(o.flags&&o.flags.length?'<div style="margin-top:8px">'+flagHtml(o.flags)+'</div>':'')+'</div>';
  html+=detailField('Classification',o.cls);
  html+=detailField('Max sentence',o.max);
  if(o.min)html+=detailField('Minimum sentence',o.min);
  html+=detailField('Sentencing guideline',o.guideline);
  if(o.guideline_src&&o.guideline_src.length)html+='<div class="detail-field"><p class="flabel">Guideline source</p><p>'+o.guideline_src.map(function(s){return '<a href="'+escHtml(s.url)+'" target="_blank" rel="noopener">'+escHtml(s.label)+'</a>';}).join(' · ')+'</p></div>';
  html+=detailField('Who charges',lab[0]+(o.auth_note?' — '+o.auth_note:''));
  html+=detailField('GAP route',o.gap);
  html+=detailField('Straight charge',o.straight);
  html+=detailField('Interview',o.interview);
  if(o.src&&o.src.length)html+='<div class="detail-field"><p class="flabel">Interview / court-clock sources</p><p>'+o.src.map(function(s){return '<a href="'+escHtml(s.url)+'" target="_blank" rel="noopener">'+escHtml(s.label)+'</a>';}).join(' · ')+'</p></div>';
  html+=detailField('Out-of-court disposal',o.oocd);
  html+=detailField('Time limit',o.time);
  if(o.consent)html+=detailField('Consent to prosecute',o.consent);
  html+=detailField('Notes',o.notes);
  html+=detailField('CPS or police?',o.cps);
  html+=detailField('Court presentation clock',o.clock);
  html+=detailField('Case file must contain',o.file);
  html+='<div class="detail-field"><p class="flabel">Linked sections</p><p>'+o.links+'</p></div>';
  return html;
}
function caseDetailHtml(idx){
  var c=CASES[idx];
  var badge=c.status==='bailii'
    ?'<span class="badge badge-verified">✓ Checked against BAILII / National Archives</span>'
    :'<span class="badge badge-tocheck">Caution: Not held on BAILII — standard authority, verify elsewhere</span>';
  var html='<div class="detail-head"><h2>'+escHtml(c.case)+'</h2>'
    +'<p class="muted">'+escHtml(c.cite)+' · '+escHtml(c.theme)+'</p>'
    +'<div class="badges">'+badge+'</div></div>';
  html+=detailField('Principle',c.principle);
  html+=detailField('When it matters to a supervisor',c.when);
  if(c.url)html+='<div class="detail-field"><p class="flabel">Judgment</p><p><a href="'+escHtml(c.url)+'" target="_blank" rel="noopener">Read the judgment ↗</a></p></div>';
  return html;
}
function openOffenceDetail(idx){
  openSection('offences');
  detailMode.offences=idx;
  document.getElementById('offence-list').innerHTML=
    '<button type="button" class="btn secondary" onclick="exitDetail(\'offences\')">‹ Back to results</button>'
    +offenceDetailHtml(idx);
  // Land on the detail itself, below the sticky nav — the section intro
  // is long, so scrolling to the top would leave the detail below the fold.
  setTimeout(function(){scrollToEl(document.getElementById('offence-list'));},30);
}
function openCaseDetail(idx){
  openSection('cases');
  detailMode.cases=idx;
  document.getElementById('case-list').innerHTML=
    '<button type="button" class="btn secondary" onclick="exitDetail(\'cases\')">‹ Back to results</button>'
    +caseDetailHtml(idx);
  // Land on the detail itself, below the sticky nav.
  setTimeout(function(){scrollToEl(document.getElementById('case-list'));},30);
}
function openOffenceByName(name){
  var q=norm(name);
  var exact=-1,first=-1;
  for(var i=0;i<OFFENCES.length;i++){
    var n=norm(OFFENCES[i].name);
    if(n.indexOf(q)>=0&&first<0)first=i;
    if(n===q){exact=i;break;}
  }
  var idx=exact>=0?exact:first;
  if(idx>=0)openOffenceDetail(idx);
  else{openSection('offences');document.getElementById('offence-search').value=name;filterOffences();}
}
function exitDetail(key,silent){
  detailMode[key]=null;
  if(key==='offences')renderOffenceList();
  else renderCaseList();
}
/* --- Hero search --- */
function heroSearch(){
  var q=document.getElementById('hero-search').value.trim();
  var box=document.getElementById('hero-results');
  if(!box)return;
  if(!q){box.innerHTML='';return;}
  var nq=norm(q),hits=[];
  SECTIONS.forEach(function(s){
    if(s.key==='offences'||s.key==='cases')return;
    /* v9: match title, keywords and blurb — the kw field was stored but
       never searched, so "MG3" or "breach" found nothing even though the
       sections exist. Title matches still rank by section order. */
    if(norm(s.title).indexOf(nq)>=0||norm(s.kw).indexOf(nq)>=0||norm(s.blurb).indexOf(nq)>=0)hits.push({kind:'Section',label:s.title,sub:s.count,sec:s});
  });
  OFFENCES.forEach(function(o,i){
    if(norm(o.name).indexOf(nq)>=0)hits.push({kind:'Offence',label:o.name,sub:o.statute,off:i});
  });
  var total=hits.length;
  var list=hits.slice(0,5).map(function(h){
    if(h.off!=null){
      return '<button type="button" class="hero-result" onclick="openOffenceByName('+JSON.stringify(OFFENCES[h.off].name).replace(/"/g,'&quot;')+')"><span class="kind">Offence</span><b>'+escHtml(h.label)+'</b><span class="sub">Offences A–Z · '+escHtml(h.sub)+'</span></button>';
    }
    return '<button type="button" class="hero-result" onclick="heroGo('+JSON.stringify(h.sec.key).replace(/"/g,'&quot;')+')"><span class="kind">Section</span><b>'+escHtml(h.label)+'</b><span class="sub">'+escHtml(h.sub)+'</span></button>';
  }).join('');
  var more=total>5?'<button type="button" class="hero-result" onclick="heroGoOffences()"><span class="kind">More</span><b>Show all '+total+' matches in Offences A–Z</b></button>':'';
  box.innerHTML=list+more||'<div class="hero-noresult">No matches. Try "theft", "bail", "caution" or "Turnbull".</div>';
}
function heroGo(key){
  /* v8: with no key (Enter), open the best match — the
     first result row. Previously this silently did nothing. */
  if(!key){
    var first=document.querySelector('#hero-results .hero-result');
    if(first){first.click();return;}
    heroSearch();
    var retry=document.querySelector('#hero-results .hero-result');
    if(retry){retry.click();}
    return;
  }
  document.getElementById('hero-results').innerHTML='';
  openSection(key);
}
function heroGoOffences(){
  var q=document.getElementById('hero-search').value.trim();
  document.getElementById('hero-results').innerHTML='';
  openSection('offences');
  document.getElementById('offence-search').value=q;
  filterOffences();
}
/* --- Orders index --- */
function jumpToOrder(name){
  var cards=document.querySelectorAll('.order-card[data-order-name]');
  for(var i=0;i<cards.length;i++){
    if(cards[i].getAttribute('data-order-name')===name){scrollToEl(cards[i]);return;}
  }
}
document.addEventListener('DOMContentLoaded',function(){
  renderOffenceList();
  renderCaseList();
  renderAuthList();
  flowPickInit();
  showOocd(0);
  wireChecklist();
  var h=(location.hash||'').slice(1);
  if(h&&ANCHOR_SECTION[h]){
    openSection(ANCHOR_SECTION[h],h);
    // The browser natively scrolls to a URL fragment on load, which would
    // put a section heading under the sticky nav and hide the back button
    // and breadcrumb. Strip the fragment now (replaceState never scrolls),
    // then correct the landing once load has finished and restore the
    // fragment in the URL for sharing. Skipped if the user has already
    // navigated somewhere else.
    try{history.replaceState(history.state,'',location.pathname+location.search);}catch(e){}
    var fixLanding=function(){
      if(document.body.dataset.view!==ANCHOR_SECTION[h])return;
      var sec=ANCHOR_SECTION[h],meta=sectionByKey(sec);
      var own=meta?meta.anchor:sec;
      if(h===own){window.scrollTo(0,0);}
      else{scrollToEl(document.getElementById(h));}
      try{history.replaceState(history.state,'','#'+h);}catch(e){}
    };
    window.addEventListener('load',function(){setTimeout(fixLanding,150);});
    setTimeout(fixLanding,900);
  }
});

