In primul rand, in UK, o firma trebuie sa se inregistreze in scopuri de TVA daca cifra de afaceri taxabilă depășește 90000 GBP în ultimele 12 luni sau daca firma estimează că va depăși 90000 GBP în următoarele 30 de zile. Există și posibilitatea înregistrării sub acest prag, dar lucrul asta este voluntar.
Checksum valid = numărul respectă regula matematică.
VAT valid = numărul este recunoscut ca număr de TVA înregistrat de autoritatea fiscală.
Un număr poate trece verificarea checksum, dar să nu aparțină niciunei firme.
Teoretic as putea sa generez numere care respectă checksum-ul si sa tot intreb HMRC dacă numerele sunt înregistrate.
Dar practic asta nu este o idee buna, deoarece as genera un volum f mare de cereri si de asemenea as putea incalca termenii de utilizare sau restricțiile API-ului.
Scopul declarat al API-ului HMRC este verificarea numerelor VAT, nu descoperirea lor prin brute force.
HMRC precizează că o factură VAT trebuie să conțină numele, adresa și numărul VAT al furnizorului.
Companies Regulations din 2015 cere afișarea anumitor date ale companiei pe website, dar nu include si numărul VAT în lista respectivă.
De asta website crawling nu poate garanta acoperirea populației VAT-registered.
Am gasit o sursa juridica (Electronic Commerce Regulations 2002) care prevede că un furnizor de servicii online care desfășoară o activitate supusă TVA trebuie să pună la dispoziție numărul său VAT, într-o formă ușor, direct și permanent accesibilă.
Astfel, companiile care furnizează servicii online ar putea avea o probabilitate mai mare sa publice numarul VAT în paginile website-urilor decât companiile din alte categorii.

Daca gasesc un numar VAT valid, dar HMRC returneaza un alt nume sau o alta adresa decat cele ale furnizorului cautat, acel numar VAT nu ar trebui atribuit automat.
Este mai bine sa las numarul VAT gol decat sa atribui unui furnizor un numar VAT gresit.

Surse de date:
BasicCompanyDataAsOneFile-2026-11-01.zip
(Amprenta SHA-256 a arhivei: C64FB0B5538D9B7A1E1AE4D8388F9C414B550270645F7F71837708C718ED78CB)
(CompanyNumber este utilizat drept identificator principal al companiei)
Brave Search API
(Răspunsurile JSON sunt salvate local pentru a putea fi analizate ulterior fără repetarea inutilă a interogărilor API)
Surse web publice
(Companycheck, Endole, Dataindex, vat-lookup.co.uk)
HMRC
(Verificarea urmărește atât validitatea numărului VAT, cât și asocierea cu firma)

In ceea ce priveste esantionul, nu o sa selectez companii despre care știu deja că au numarul VAT publicat.
O sa analizez separat companiile cu website și cele fără website.
Pentru fiecare website o să salvez pagina și fragmentul în care apare numărul VAT.

O companie cu statusul active în Companies House nu desfășoară neapărat activitate comercială în prezent. Unele companii sunt înregistrate ca dormant company (SIC: 99999).
Eșantionul: am selectat 300 de companii din Companies House, folosind eșantionarea stratificată proporțională după secțiunile SIC (echivalentul codului CAEN), cu un random seed fix (10) pentru a pastra aceeasi selectie.
Am exclus companiile cu SIC: 99999 și am păstrat companiile cu SIC: None Supplied într-o categorie distinctă, numită Unknown.
Am ales 300 de companii în loc de 100 spre exemplu pentru că mi s-a părut un eșantion rezonabil pentru a obține un rezultat cu o precizie bună, fără să fiu nevoit să procesez un volum foarte mare de companii.
Totuși abordarea mea nu garantează că fiecare sector SIC va fi reprezentat și nici că rezultatele se aplică direct furnizorilor din cerința de business.

Arhitectura soluției:
Companies House Dataset -> Filtrarea populatiei -> Esantionarea stratificata -> Imbogatirea datelor -> Generarea interogarilor -> Brave Search API -> Salvarea raspunsurilor JSON -> Extragerea candidatilor VAT -> Normalizarea si deduplicarea -> Validarea checksum -> Evaluarea dovezilor -> Verificarea HMRC -> Consolidarea rezultatelor -> Auditul global

Cand vine vorba de descoperirea numerelor VAT, o să păstrez sursa exactă a fiecărui număr descoperit și o să verific atât validitatea lui prin HMRC, cât și asocierea cu firma.
Chiar dacă am exclus companiile cu SIC: 99999, tot am mai găsit dormant companies în eșantion.
Am descoperit că în footer-ul unei pagini cu informații despre o companie poate apărea un număr VAT, dar acel număr VAT să fie al site-ului și nu al firmei căutate.
Am descoperit că un număr VAT poate să fie valid, dar HMRC să returneze un nume puțin diferit față de numele firmei căutate și altă adresă (SIMPSON (RYE HARBOUR) LIMITED și SIMPSON & RYE LTD).
Am descoperit că un număr VAT poate să fie valid, dar HMRC să returneze un alt nume față de numele firmei căutate și aceeași adresă, în cazul în care firma și-a schimbat numele recent (TOWN & COUNTRY (SALES & REPAIR) LTD și TOWN & COUNTRY WALL TIES LTD).
După prima testare, am obținut doar 5 companii cu VAT confirmat și am identificat 3 probleme ale abordării mele:
Rezultate irelevante: multe numere VAT extrase aparțin altor companii.
Acoperire redusă: doar 20 dintre cele 300 de companii au candidați VAT extrași.
Dependența de agregatoare: numeroase rezultate sunt de pe site-uri de verificare VAT (de exemplu vat-lookup.co.uk).
Am mai identificat o problemă după prima rundă de căutări, faptul că toate răspunsurile au country = "us".
Parametrul country influențează relevanța și ordonarea rezultatelor. Nu este un filtru strict care exclude toate paginile din alte țări.
Totuși merită testat dacă cu country=GB obțin mai multe numere VAT asociate corect cu companiile.
De asemenea, fișierul Companies House original conține câmpul RegAddress.PostCode, dar eu nu l-am inclus în lista de coloane exportate atunci când am generat eșantionul de 300 de companii.
Am creat un script separat care caută exclusiv cele 300 de companii după CompanyNumber și adaugă codul poștal și adresa într-un nou CSV, fără să modifice eșantionul original.
Aceste informații permit interogări de forma: site:dataindex.online/postalcode/postcode/ "S25 3QZ"
O problemă majoră este că deoarece unele site-uri (Companycheck și Endole) interzic explicit extragerea automată a datelor de pe site prin scraping în condițiile de utilizare, nu pot să descarc paginile web și să transform conținutul lor HTML în text. Extractorul caută numere VAT în câmpurile title, description, url și extra_snippets din fișierele JSON salvate. Astfel, se pierd mulți candidați VAT.
După a doua testare, am obținut 33 companii cu VAT confirmat, dar trebuie să menționez că am ajuns la acest număr folosind atât componente automatizate, cât și investigații manuale, din cauza problemei prezentate mai sus.
Auditul afișează perechile companie–VAT confirmate, versiunile în care acestea apar și etapele de descoperire asociate.

Problema principală a acestui task este că fără documente fiscale, folosind doar surse publice, poți construi un set de date corect, verificat, doar până la un anumit punct, după acel punct nu ai de unde să știi dacă firmele pentru care nu ai găsit un număr VAT, chiar nu sunt înregistrate în scopuri de TVA sau doar nu le-ai găsit numărul VAT.
Astfel, un dataset corect, complet, cu numerele VAT pentru toți furnizorii din cei 40000, care chiar sunt înregistrați în scopuri de TVA, nu se poate construi doar din surse publice, ci doar cu ajutorul documentelor fiscale și surselor de date comerciale.
Cu ajutorul documentelor fiscale (facturilor) și surselor de date comerciale ar crește atât acoperirea, cât și precizia.
Din cauză că nu toți furnizorii sunt înregistrați în scopuri de TVA, chiar și cu resurse nelimitate, nu poți ajunge la o acoperire de 100%.
În cadrul proiectului, puterea de procesare nu este principala limitare, astfel încât să se impună neapărat folosirea unui cluster.
Pentru 40000 furnizori, un singur server cu procesare asincronă și o coadă persistentă de sarcini ar putea fi suficient, în funcție de volumul efectiv și de limitele surselor.
Limitările principale sunt: disponibilitatea informațiilor pe internet, limitele de interogare ale API-urilor și restricțiile impuse de site-uri.
Infrastructura proxy ar putea ajuta prin distribuirea traficului autorizat și redundanță la nivel de rețea, dar ar deveni relevantă în special dacă aș implementa accesarea directă a unui număr mare de website-uri.
Echipa de adnotare ar putea ajuta când vine vorba de cazurile ambigue, întrucât un extractor automat ar putea identifica un număr VAT fără să înțeleagă cui îi aparține. În producție, aș trimite la echipa de adnotare cazurile ambigue și un eșantion aleatoriu de rezultate automate, pentru controlul calității.
Aplicarea celor 4 strategii de căutare (numele companiei + VAT registration number, numele companiei + VAT, numele companiei + CompanyNumber, numele companiei + codul poștal) pentru 40000 furnizori ar presupune 160000 interogări API, ceea ce ar însemna 800$ (am considerat 5$ pentru 1000 interogări API).
La acest cost se mai adaugă crawling budget (lățime de bandă pentru descărcarea paginilor, spațiu de stocare pentru răspunsurile API, eventual proxy services pentru acces distribuit la surse), costul asociat surselor de date comerciale și costul asociat echipei de adnotare.
Principala limitare operațională: capacitatea surselor externe și a serviciilor de verificare de a susține volumul de cereri (restricții privind numărul maxim de cereri pe care un serviciu îți permite să le efectuezi într-un anumit interval de timp, erori http 403, 429, timeout).
În producție, aș monitoriza numărul de cereri pe secundă, erorile http 403 acces interzis, erorile http 429 too many requests și consumul de resurse (CPU/RAM).
Când vine vorba de monitorizarea datelor, aș verifica câte companii au candidați VAT extrași și cât de frecvente sunt rezultatele fals pozitive.
În ceea ce privește monitorizarea economică, aș analiza costul intervenției umane și dacă soluția este rentabilă.
Un pipeline care funcționează azi poate produce rezultate slabe mâine, chiar dacă nu generează nicio eroare.

Setul de date construit nu reprezintă un adevăr permanent, ci o imagine a realității la un anumit moment.
Din cauză că o companie fără VAT poate obține unul și un VAT valid poate deveni invalid, setul de date ar trebui actualizat periodic.
Dar totuși nu aș executa întregul pipeline de descoperire VAT pentru toate companiile în fiecare zi, deoarece ar fi ineficient atât economic, cât și operațional.
Aș identifica doar companiile care trebuie actualizate folosind snapshoturile periodice Companies House, aș compara înregistrările pe baza CompanyNumber (deoarece numele și adresa firmei se pot schimba).
Aș iniția descoperirea VAT doar pentru companiile nou apărute.
Pentru companiile pentru care am deja număr VAT confirmat, nu trebuie să repet întregul proces de descoperire, aș reverifica numărul VAT cunoscut prin HMRC cel puțin lunar, dacă nu săptămânal.
Pe lângă verificările periodice, aș implementa actualizări declanșate de anumite evenimente (de exemplu când apare un furnizor nou în ERP).
De asemenea, nu aș suprascrie pur și simplu informațiile vechi atunci când descopăr o modificare, aș păstra și istoricul.

Pentru a afla dacă setul de date este greșit la scară largă, m-aș putea folosi de faptul că echipa de achiziții deține deja numerele VAT pentru o treime din cei 40000 furnizori pentru a construi un fel de benchmark.
Mai întâi aș valida actualitatea numerelor VAT ale celor 13333 furnizori, apoi aș elimina numărul VAT din datele de intrare și apoi aș executa pipeline-ul.
Apoi aș compara rezultatele cu numerele VAT cunoscute și aș calcula acoperirea și precizia.
Astfel, aș putea să evaluez capacitatea pipeline-ului de a redescoperi numere VAT cunoscute.

În ceea ce privește sursele web publice (Companycheck, Endole, Dataindex, vat-lookup.co.uk), chiar dacă acestea sunt accesibile gratuit, ele ar putea avea restricții privind redistribuirea comercială.
Cu Dataindex aș fi mai prudent să zic așa înainte de integrarea într-un produs comercial, întrucât pe Dataindex am găsit numărul VAT pentru TOWN & COUNTRY (SALES & REPAIR) LTD, dar când l-am introdus în HMRC, HMRC a returnat TOWN & COUNTRY WALL TIES LTD, ceea ce înseamnă că site-ul nu este tocmai actualizat dpdv al denumirilor actuale ale firmelor.

Când vine vorba de Germania, problema de business rămâne aceeași, dar problema de achiziție, identificare și verificare a datelor se schimbă.
În primul rând, în Germania, există USt-IdNr (echivalentul numărului VAT) și Steuernummer, iar prin lege, facturile germane pot utiliza fie Steuernummer, fie USt-IdNr.
Prin urmare, dacă descoperi USt-IdNr pentru o companie germană, nu ai garanția că acest identificator apare pe toate facturile emise de compania respectivă.
Formatul numerelor VAT este tot de 9 cifre, iar pentru validare se folosește VIES.
Este f important faptul că checksum-ul este diferit, astfel algoritmul checksum trebuie înlocuit cu cel german.
De asemenea, Germania a început introducerea progresivă a unui nou identificator economic în 2024: W-IdNr.
W-IdNr este de fapt USt-IdNr (numărul VAT), urmat de 5 cifre.
Acest lucru nu ar fi în mod normal o problemă, deoarece un extractor ar putea extrage exclusiv secvența DE urmată de 9 cifre și să o clasifice drept candidat VAT, chiar dacă sursa îl prezintă drept W-IdNr, doar că existența unui W-IdNr nu demonstrează automat existența unui USt-IdNr activ.
Prin urmare, aș introduce clasificarea explicită a identificatorilor.
Principalul avantaj al Germaniei (și probabil cea mai importantă oportunitate de a crește acoperirea) este că website-urile comerciale germane au, în general, o secțiune denumită Impressum, care conține informații juridice despre operatorul website-ului.
Conform DDG, furnizorii de servicii digitale care intră sub incidența legii trebuie să pună la dispoziție anumite informații de identificare, inclusiv identificatorul VAT sau economic, dacă îl dețin, conform prevederilor aplicabile.
Totuși, existența obligației legale nu garantează că fiecare companie are un website, că deține un USt-IdNr sau că pagina Impressum este actualizată.
În UK, numărul VAT putea să apară în multe locuri diferite (footer, contact, about us, termeni și condiții), în Germania aș prioritiza pagina Impressum.
Avantajele ar fi: mai puține pagini descărcate pentru fiecare companie, costuri de crawling mai mici și mai puține rezultate irelevante.
Principalul dezavantaj al Germaniei este că VIES nu returnează numele și adresa firmelor ca HMRC, el returnează doar dacă numărul VAT este valid.
De asemenea, în Germania, CompanyNumber nu mai poate fi utilizat ca identificator principal al companiei, el trebuie interpretat împreună cu tipul registrului și instanța de înregistrare.
Din cauza limitărilor lui VIES, aș implementa un mecanism de verificare bazat pe mai multe categorii de dovezi.
Dacă VIES nu îmi oferă numele firmei, aș construi un lanț de dovezi care să susțină asocierea.
În Germania, aș evita să acord automat statusul verified pe baza unui simplu răspuns VIES pozitiv.
Pipeline-ul ar supraviețui să zic așa, dar implementarea actuală ar trebui puțin modificată.
Nu aș construi un proiect complet nou pentru Germania, deoarece mare parte din componente rezolvă probleme independente de țară.
De exemplu, aș reutiliza executorul Brave API și salvarea răspunsurilor JSON, dar aș adapta generarea interogărilor, algoritmul checksum, verificarea numerelor VAT și normalizarea numelor și adreselor firmelor.