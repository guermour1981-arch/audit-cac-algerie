from ..lettres import montant_en_lettres_langue

CODE = "en"
RTL = False
MOIS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def date_longue(d):
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def fmt(montant):
    return f"{montant:,.2f}"


def lettres(montant):
    return montant_en_lettres_langue(montant, "en")


ORGANE = {
    "SPA": "the Board of Directors", "EPE": "the Board of Directors", "EPIC": "the Board of Directors",
    "SARL": "the Manager", "EURL": "the Manager", "SNC": "the Manager", "ASSO": "the Executive Bureau",
    "": "the management body",
}
DESTINATAIRE = {
    "SPA": "To the General Meeting of Shareholders of {nom}",
    "EPE": "To the General Meeting of Shareholders of {nom}",
    "SARL": "To the General Meeting of Partners of {nom}",
    "SNC": "To the General Meeting of Partners of {nom}",
    "EURL": "To the Sole Partner of {nom}",
    "ASSO": "To the General Assembly of the association {nom}",
    "EPIC": "To the Board of Directors of {nom}",
    "": "To the General Meeting of {nom}",
}
ARTICLE_CONVENTIONS = {
    "SPA": "Article 628 of the Commercial Code",
    "EPE": "Article 628 of the Commercial Code",
    "SARL": "the Articles of Association of the company",
    "EURL": "the Articles of Association of the company",
    "": "the applicable legal provisions",
}
FORMES = {
    "SPA": "Joint-stock company (SPA)", "SARL": "Limited liability company (SARL)",
    "EURL": "Single-member limited liability company (EURL)", "SNC": "General partnership (SNC)",
    "EPE": "State-owned enterprise (EPE)", "EPIC": "Public industrial and commercial institution (EPIC)",
    "ASSO": "Association", "AUTRE": "",
}

T = {
    "titre_general": "Statutory Auditor's General Report",
    "sous_titre_general": "Independent auditor's report on the financial statements for the year ended {fin}",
    "titre_special": "Statutory Auditor's Special Report",
    "sous_titre_special": "Regulated agreements – year ended {fin}",
    "partie1": "Part 1 – Report on the audit of the financial statements",
    "partie2": "Part 2 – Specific verifications and information",
    "titre_opinion": {"sans_reserve": "Opinion", "avec_reserve": "Qualified opinion",
                      "defavorable": "Adverse opinion", "impossibilite": "Disclaimer of opinion"},
    "titre_fondement": {"sans_reserve": "Basis for opinion", "avec_reserve": "Basis for qualified opinion",
                        "defavorable": "Basis for adverse opinion", "impossibilite": "Basis for disclaimer of opinion"},
    "observations": "Emphasis of matter",
    "questions_cles": "Key audit matters",
    "autres_points": "Other matter",
    "resp_direction": "Responsibilities of management for the financial statements",
    "resp_auditeur": "Auditor's responsibilities for the audit of the financial statements",
    "verifications": "Specific verifications",
    "irregularites": "Irregularities and inaccuracies",
    "informations_legales": "Information required by law and regulations",
    "audit_effectue": "We have audited the financial statements of {nom}",
    "audit_designe": "We were engaged to audit the financial statements of {nom}",
    "perimetre": (", which comprise the balance sheet as at {fin}, the income statement, the cash flow statement and the statement "
                  "of changes in equity for the year then ended, and the notes to the financial statements, including a summary of "
                  "significant accounting policies."),
    "chiffres": (" These financial statements show total assets of DZD {total} ({total_l}) and a net {nature} of DZD {res} ({res_l})."),
    "beneficiaire": "profit", "deficitaire": "loss",
    "avis_sans_reserve": ("In our opinion, the accompanying financial statements are regular and sincere and present fairly, in all "
                          "material respects, the financial position of the entity as at {fin}, and its financial performance and its "
                          "cash flows for the year then ended in accordance with the Financial Accounting System (SCF)."),
    "avis_avec_reserve": ("In our opinion, except for {motif} described in the « {titre_f} » section of our report, the accompanying "
                          "financial statements are regular and sincere and present fairly, in all material respects, the financial "
                          "position of the entity as at {fin}, and its financial performance and its cash flows for the year then ended "
                          "in accordance with the Financial Accounting System (SCF)."),
    "motif_anomalies": "the effects of the matter", "motif_limitation": "the possible effects of the matter",
    "avis_defavorable": ("In our opinion, because of the significance of the matter described in the « {titre_f} » section of our "
                         "report, the accompanying financial statements are not regular and sincere and do not present fairly the "
                         "financial position of the entity as at {fin}, and its financial performance and its cash flows for the year "
                         "then ended in accordance with the Financial Accounting System (SCF)."),
    "avis_impossibilite": ("We do not express an opinion on the accompanying financial statements. Because of the significance of the "
                           "matter described in the « {titre_f} » section of our report, we have not been able to obtain sufficient "
                           "appropriate audit evidence to provide a basis for an audit opinion on these financial statements."),
    "conclusion_arrete": ("Within the meaning of the Order setting the content of the statutory auditor's reporting standards, this "
                          "opinion constitutes {certification}."),
    "certification": {"sans_reserve": "an unqualified certification", "avec_reserve": "a qualified certification",
                      "defavorable": "a refusal to certify", "impossibilite": "a refusal to certify"},
    "normes": ("We conducted our audit in accordance with Algerian Auditing Standards (NAA). Our responsibilities under those standards "
               "are further described in the « Auditor's responsibilities for the audit of the financial statements » section of our "
               "report."),
    "independance": ("We are independent of the entity in accordance with the ethical requirements that are relevant to our audit of the "
                     "financial statements in Algeria, in particular Law No. 10-01 of 29 June 2010 and the profession's code of ethics, "
                     "and we have fulfilled our other ethical responsibilities in accordance with these requirements."),
    "suffisance": {
        "sans_reserve": "We believe that the audit evidence we have obtained is sufficient and appropriate to provide a basis for our opinion.",
        "avec_reserve": "We believe that the audit evidence we have obtained is sufficient and appropriate to provide a basis for our qualified opinion.",
        "defavorable": "We believe that the audit evidence we have obtained is sufficient and appropriate to provide a basis for our adverse opinion.",
    },
    "probleme_a_decrire": "[Describe the matter giving rise to the disclaimer of opinion.]",
    "renvoi_note": " (note {note} to the financial statements)",
    "opinion_non_modifiee": "Our opinion is not modified in respect of this matter.",
    "qc_intro": ("Key audit matters are those matters that, in our professional judgment, were of most significance in our audit of the "
                 "financial statements of the current period. These matters were addressed in the context of our audit of the financial "
                 "statements as a whole, and in forming our opinion thereon, and we do not provide a separate opinion on these matters."),
    "qc_intro_modifiee": (" In addition to the matter described in the « {titre_f} » section, we have determined the matters described "
                          "below to be the key audit matters to be communicated in our report."),
    "qc_aucune": "We have determined that there are no key audit matters to communicate in our report.",
    "qc_aucune_autre": "We have determined that there are no other key audit matters to communicate in our report.",
    "qc_raison": "Why the matter was considered to be a key audit matter: ",
    "qc_reponse": "How the matter was addressed in our audit: ",
    "direction": ("Management is responsible for the preparation and fair presentation of the financial statements in accordance with "
                  "the Financial Accounting System, and for such internal control as management determines is necessary to enable the "
                  "preparation of financial statements that are free from material misstatement, whether due to fraud or error."
                  "\n\nIn preparing the financial statements, management is responsible for assessing the entity's ability to continue "
                  "as a going concern, disclosing, as applicable, matters related to going concern and using the going concern basis of "
                  "accounting unless management either intends to liquidate the entity or to cease operations, or has no realistic "
                  "alternative but to do so."),
    "arrete_le": " The financial statements were approved by {organe} on {date}.",
    "arrete": " The financial statements were approved by {organe}.",
    "gerance_sarl": ("\n\nIn accordance with Article 584 of the Commercial Code, the Manager prepares the inventory, the annual accounts "
                     "and the management report, and submits them to the partners for approval within six months of the year end, "
                     "together with the statutory auditor's report."),
    "auditeur_impossibilite": ("Our responsibility is to conduct an audit of the financial statements in accordance with Algerian Auditing "
                               "Standards and to issue an auditor's report. However, because of the matter described in the « Basis for "
                               "disclaimer of opinion » section, we were not able to obtain sufficient appropriate audit evidence to provide "
                               "a basis for an audit opinion on these financial statements.\n\nWe are independent of the entity in accordance "
                               "with the ethical requirements applicable in Algeria, and we have fulfilled our other ethical responsibilities "
                               "in accordance with these requirements."),
    "auditeur": (
        "Our objectives are to obtain reasonable assurance about whether the financial statements as a whole are free from material "
        "misstatement, whether due to fraud or error, and to issue an auditor's report that includes our opinion. Reasonable assurance "
        "is a high level of assurance, but is not a guarantee that an audit conducted in accordance with the NAA will always detect a "
        "material misstatement when it exists. Misstatements can arise from fraud or error and are considered material if, "
        "individually or in the aggregate, they could reasonably be expected to influence the economic decisions of users taken on "
        "the basis of these financial statements."
        "\n\nAs part of an audit in accordance with the NAA, we exercise professional judgment and maintain professional scepticism "
        "throughout the audit. We also:"
        "\n– identify and assess the risks of material misstatement of the financial statements, whether due to fraud or error, "
        "design and perform audit procedures responsive to those risks, and obtain audit evidence that is sufficient and appropriate "
        "to provide a basis for our opinion;"
        "\n– obtain an understanding of internal control relevant to the audit in order to design audit procedures that are "
        "appropriate in the circumstances, but not for the purpose of expressing an opinion on its effectiveness;"
        "\n– evaluate the appropriateness of accounting policies used and the reasonableness of accounting estimates and related "
        "disclosures made by management;"
        "\n– conclude on the appropriateness of management's use of the going concern basis of accounting and, based on the audit "
        "evidence obtained, whether a material uncertainty exists related to events or conditions that may cast significant doubt "
        "on the entity's ability to continue as a going concern;"
        "\n– evaluate the overall presentation, structure and content of the financial statements, including the disclosures, and "
        "whether the financial statements represent the underlying transactions and events in a manner that achieves fair presentation."
        "\n\nWe communicate with those charged with governance regarding, among other matters, the planned scope and timing of the "
        "audit and significant audit findings, including any significant deficiencies in internal control that we identify during our audit."
    ),
    "auditeur_qc": ("\n\nFrom the matters communicated with those charged with governance, we determine those matters that were of most "
                    "significance in the audit of the financial statements of the current period and are therefore the key audit "
                    "matters, which we describe in our report."),
    "verif": ("We have also performed, in accordance with the professional standards applicable in Algeria, the specific verifications "
              "required by law.\n\nWe have no matters to report as to the fair presentation and the consistency with the financial "
              "statements of the information given in the management report prepared by {organe} and in the documents addressed "
              "{destinataires} with respect to the financial position and the financial statements."),
    "dest_sarl": "to the partners pursuant to Article 585 of the Commercial Code",
    "dest_autres": "to the shareholders or partners",
    "irreg": "We have not identified any irregularities or inaccuracies without impact on the financial statements that would require mention.",
    "info_cp": ("We draw your attention to the fact that the entity's equity has fallen below one quarter of its share capital. The "
                "provisions of the Commercial Code relating to this situation apply."),
    "info_delai": ("We report that the timetable for the approval of the accounts and the general meeting did not allow the legal "
                   "deadlines for making our report available to be met."),
    "info_aucune": "We have no other information to bring to your attention pursuant to legal and regulatory requirements.",
    "sp_introduction": "Purpose of the report",
    "sp_intro": ("In our capacity as statutory auditor of {nom}, we hereby present our report on the agreements referred to in "
                 "{article}, for the year ended {fin}."),
    "sp_intro_sarl": (" As the Commercial Code does not provide for a regime of regulated agreements for this form of company, this "
                      "report is issued pursuant to the provisions of the Articles of Association."),
    "sp_intro_suite": ("\n\nIt is not our responsibility to ascertain the existence of such agreements, but to inform you, on the basis of "
                       "the information provided to us, of the main terms and conditions of those agreements brought to our attention or "
                       "which we may have discovered during our engagement, without expressing an opinion on their usefulness or "
                       "appropriateness. It is your responsibility to assess the interest involved in entering into these agreements "
                       "with a view to approving them."),
    "sp_conventions": "Agreements",
    "sp_aucune": ("We inform you that we have not been advised of any agreement referred to in {article}, entered into during the year "
                  "or whose performance continued during the year, and that we have not discovered any during our engagement."),
    "sp_nouvelles": "Agreements entered into and authorised during the year",
    "sp_aucune_nouvelle": "We have not been advised of any agreement authorised during the year.",
    "sp_non_autorisees": "Agreements entered into without prior authorisation",
    "sp_non_autorisees_intro": "We report the following agreements, which were not subject to the prior authorisation procedure:\n\n",
    "sp_anterieures": "Agreements entered into in prior years and still in force",
    "sp_aucune_anterieure": "We have not been advised of any prior-year agreement whose performance continued during the year.",
    "cv_personne": "Person concerned: {personne} ({qualite}).",
    "cv_objet": "Nature and purpose: {objet}",
    "cv_modalites": "Terms and conditions: {modalites}",
    "cv_montant": "Amount recognised for the year: DZD {montant} ({lettres}).",
    "cv_autorisation": "Prior authorisation: {date}.",
    "cv_autorisation_oui": "Prior authorisation: yes.",
    "cv_non_autorisee": "This agreement was not subject to prior authorisation.",
    "entete": "{nom} – Statutory Auditor",
    "agrement": "Approval No. {numero}",
    "capital": "with share capital of DZD {montant}",
    "rc": "Trade register {numero}", "nif": "Tax ID {numero}",
    "page": "Page",
    "fait_a": "{lieu}, {date}", "le": "{date}",
    "signataire": "The Statutory Auditor",
    "inscription": "Registered with the National Chamber under No. {numero}",
    "annexe": "Appendix",
    "annexe_texte": ("Financial statements for the year ended {fin} (balance sheet, income statement, cash flow statement, statement "
                     "of changes in equity and notes), initialled by the statutory auditor."),
}
