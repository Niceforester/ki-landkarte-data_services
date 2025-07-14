import re


from shared.models.company_model import CompanyModel
from shared.models.contact import Contact
from shared.models.extractor_result import ExtractorResult
from shared.models.reference import Reference
from shared.models.url_collection import URLCollection
from shared.models.use_case import UseCase


def create_company_model(extractor_result: ExtractorResult) -> CompanyModel:
    """
    Create a mock CompanyModel dictionary based on the given ExtractorResult.

    Args:
        extractor_result (dict): ExtractorResult dictionary containing keys like 'cid', 'tax_no', and 'pages'.

    Returns:
        dict: A CompanyModel dictionary populated with mock data and some fields from the extractor_result.
    """
    return CompanyModel(
        cid=extractor_result.cid,
        tax_no=extractor_result.tax_no,
        urls=URLCollection(
            main="https://www.kupper-it.com/",
            career="https://jobs.kupper-it.com/",
            news="https://news.kupper-it.com/",
        ),
        logo="https://www.kupper-it.com/logo.png",
        name="Kupper IT",
        tags=["KI", "Leipzig", "Cloud Computing"],
        description_long="In Deutschland gehostet - Unsere flexiblen und innovativen IT-Lösungen für ihre Cloud Computing-Anwendung!",
        description_short="KUPPER IT GmbH – Ihr IT Unternehmen in Mitteldeutschland",
        use_cases=[
            UseCase(
                title="Haus der Sorben setzt auf die Swyx Cloud-Telefonie des Herstellers enreach",
                description="Nach einer ausführlichen Beratung durch das Team der INFOTECH hat für das Haus der Sorben in Bautzen sowie das Haus der Wenden in Cottbus sowie allen weiteren Standorten die Festnetztelefonanlage in die Swyx-Cloud-Plattform überführt. Mithilfe der modernen Cloud-Telefonie wurden moderne Home-Office-Arbeitsplätze geschaffen und die IT-Infrastruktur verschlankt. In der Vorbereitung wurde dafür ein ausführlicher Migrationsplan erstellt, damit der Übergang von dem einen in das andere System so geräuschlos wie möglich vonstattengehen konnte. Zudem hat das INFOTECH-Team mittels Monitoring die Weiterentwicklung der Telefonanlage im Blick, da perspektivisch betrachtet noch weitere Standorte an die Swyx-Plattform angebunden werden sollen.",
                references=[
                    Reference(
                        url="https://www.kupper-it.com/referenzen/uebersicht/haus-der-sorben",
                        company_name="Die Stiftung für das sorbische Volk",
                    )
                ],
            ),
            UseCase(
                title="Digitale Transformation im Dienste der Gemeinnützigkeit - Diakonieverein setzt auf IT-Betrieb in der Cloud",
                description="Der Verein benötigte einen erfahrenen Partner an seiner Seite, der den kompletten IT-Betrieb übernimmt, den Status sämtlicher Hard- sowie Software beziehungsweise Applikationen überprüft und stetig aktuell hält, wie auch den bestehenden Updatestau abbaut. Es galt dabei, sowohl den neuen strategischen Ausrichtungen und den Zielen des Vereinsvorstandes als auch dem Workflow der Mitarbeitenden gerecht zu werden. Zudem sollte die IT-Sicherheit und -Struktur verbessert werden. Dafür hat das Team von KUPPER IT sämtliche Systeme in die KUPPER IT Data Center und Cloud-Umgebung überführt und eine ausführliche Endgerätebetreuung inklusive User-Help-Desk eingerichtet. Darüber hinaus wurde ein Backup- und Disaster-Recovery-Plan erstellt wie auch umgesetzt, um die Ausfallsicherheit des IT-Betriebs zu gewährleisten.",
                references=[
                    Reference(
                        url="https://www.kupper-it.com/referenzen/uebersicht/diakonie-bitterfeld-wolfen",
                        company_name="Diakonie Bitterfeld-Wolfen-Gräfenhainichen",
                    )
                ],
            ),
        ],
        references=[
            Reference(
                url="https://www.lucky-bike.de/fahrrad-chemnitz/",
                company_name="LUCKY BIKE",
            )
        ],
        contact=Contact(
            contactPartner="Dipl. - Ing. Andreas Kupper",
            street="Prager Straße",
            no="15",
            zip="04103 Leipzig",
            city="Leipzig",
            phone="+49 341 305 36 0",
            email="info(at)kupper-it.com",
        ),
        last_update=extractor_result.pages[0].date,
        key_facts=[
            "25 Jahre Markterfahrung",
            "effiziente Lösungen für die Digitalisierung",
            "Top Companys auf Kununu, auch im Jahr 2024",
        ],
    )


def validate_extractor_result(extractor_result):
    """
    Validate the structure and content of an ExtractorResult dictionary.

    Args:
        extractor_result (dict): ExtractorResult to validate.

    Returns:
        tuple: (is_valid, errors)
            - is_valid (bool): True if valid, False otherwise.
            - errors: List of error messages if invalid, None if valid.
    """
    errors = []

    # 1. check CID
    cid = extractor_result.get("cid", "").strip()
    if not cid:
        errors.append("error: 'cid' is empty or missing.")

    # 2. check Tax number (Format: DE + 9 Numbers)
    tax_no = extractor_result.get("tax_no", "").replace(" ", "")
    if not re.match(r"^DE\d{9}$", tax_no):
        errors.append(
            f"error: 'tax_no' is invalid – '{extractor_result.get('tax_no', '')}'"
        )

    # 3. check Pages and Content
    pages = extractor_result.get("pages", [])
    if not pages:
        errors.append("error: 'pages' is empty or missing.")
    else:
        for i, page in enumerate(pages):
            content = page.get("content", "").strip()
            if not content:
                errors.append(f"error: 'content' on page {i + 1} is empty.")

    if errors:
        return False, errors
    return True, None
