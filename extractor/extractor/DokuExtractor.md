# Extraktor 

## 1. Ziel
Der Extractor dient dazu, aus einem gegebenen CrawlResult
semantisch relevante Informationen zu extrahieren und als strukturierten Json
zur Verfügung zu stellen. Beispiel Kupper.it


## 2. Diagramm
```plantuml
@startuml
title Extraktor


class Page {
    +url: str
    +date: str
    +html: str
}

class CrawlResult {
    +plain: str
    +pages: List<Page>
}

class ExtractedPage {
    +cid: str
    +date: str
    +content: str
}

class ExtractorResult {
    +uid: str
    +tax_no: str
    +pages: List<ExtractedPage>
}

' Hauptfunktion zur Extraktion
class DataExtraction {
    +extract_from_crawlresult(crawl: CrawlResult): ExtractorResult
}

' Dienstprogramme
class ExtractUtility {
    +generate_cid(): str
    +generate_tax_no(text: str): str
    +contains_mitteldeutschland_plz(text: str): bool
}

class HtmlParser {
    +extract_plaintext(html: str): str
}

' CLI-Einstiegspunkt
class CLI_Main {
    +main(): void
}


CrawlResult  -- Page
ExtractorResult  -- ExtractedPage
DataExtraction ..> CrawlResult
DataExtraction ..> ExtractorResult
DataExtraction ..> ExtractUtility
DataExtraction ..> HtmlParser
CLI_Main ..> DataExtraction

@enduml
```

