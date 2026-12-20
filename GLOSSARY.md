# Homi

Homi ist ein Sprachassistent mit Gesicht, der ein Zuhause über Home Assistant steuert. Er läuft zuerst bei uns. Später soll er als fertiges Gerät auch an Kunden gehen.

## Zuhause und Menschen

**Zuhause**:
Eine Wohnung oder ein Haus, in dem genau eine **Homi-Installation** läuft.
_Avoid_: Wohnung, Haus, Standort, Objekt

**Bewohner**:
Ein Mensch, der in einem **Zuhause** lebt und mit Homi spricht.
_Avoid_: Nutzer, Person, User

**Rolle**:
Was ein Mensch in einem **Zuhause** bei Homi darf: Erwachsener, Kind oder Gast. Kinder und Gäste dürfen keine Schlösser, Garagen oder Alarmanlagen steuern. Bis Homi Stimmen erkennt, hängt die Rolle am **Satelliten**, über den gesprochen wird.
_Avoid_: Recht, Berechtigung, Benutzergruppe

**Gast**:
Ein Mensch, der Homi in einem **Zuhause** benutzt, ohne dort zu leben. Ein Gast ist kein **Bewohner**.
_Avoid_: Besucher

**Kunde**:
Der Haushalt, der für eine **Homi-Installation** in seinem **Zuhause** bezahlt. Ein Kunde besteht aus einem oder mehreren **Bewohnern**.
_Avoid_: Freund, Käufer, Mandant

## Homi selbst

**Homi-Installation**:
Homi, wie er in einem bestimmten **Zuhause** eingerichtet ist und läuft, mit dessen Räumen, Geräten und Bewohnern.
_Avoid_: Instanz, System, Setup

**Homi-Box**:
Das fertige Gerät, auf dem eine **Homi-Installation** läuft und das ein **Kunde** bekommt.
_Avoid_: Mini-PC, Server, Appliance

**Box-Stufe**:
Die Ausbaustufe einer **Homi-Box**: Basis ohne Grafikkarte oder Voll mit Grafikkarte für eine lokale **KI-Anbindung**.
_Avoid_: Edition, Tarif, Modell

**Zuhause-Beschreibung**:
Alles Homi-Eigene eines **Zuhauses**, das Home Assistant nicht kennt: **Persönlichkeit**, Menschen und ihre **Rollen**, welche Geräte Homi steuern darf, und Homis Regeln. Geräte, ihre Namen und Räume gehören nicht dazu.
_Avoid_: Konfiguration, Config, homi.lokal

**Prototyp**:
Die erste **Homi-Box**, Stufe Basis, die wir im **Test-Zuhause** erproben, bevor eine Homi-Box an einen **Kunden** geht.
_Avoid_: Testgerät, Muster, Demo

**Abnahmetest**:
Der Dauertest mit festen Grenzwerten, den Homi bestehen muss, bevor der **Prototyp** in Betrieb geht.
_Avoid_: Hardwaretest, Probelauf, Abnahme nach Gefühl

**Homi-Version**:
Ein freigegebener Stand von Homi, den sich jede **Homi-Box** selbst holt, nachdem er im **Test-Zuhause** gelaufen ist.
_Avoid_: Release, Update, Build

**Test-Zuhause**:
Unser eigenes **Zuhause**, in dem jede **Homi-Version** zuerst läuft, bevor Kunden sie bekommen.
_Avoid_: Testumgebung, Staging, Pilot

**KI-Anbindung**:
Der Ort, an dem Homi denkt: lokal in der **Homi-Box** oder in der Cloud. Sie wird je **Kunde** gewählt. Hören und Sprechen gehören nicht dazu, sie bleiben immer lokal.
_Avoid_: LLM, Modell, Backend

**Persönlichkeit**:
Name, Gesicht, Stimme und Weckwort, mit denen der Assistent in einem **Zuhause** auftritt. Das Gesicht ist austauschbar, Homis Gesicht ist das Standardgesicht. Die Standard-Persönlichkeit heißt Homi. Ein **Kunde** kann gegen Aufpreis eine eigene bekommen.
_Avoid_: Persona, Charakter, Skin

**Homi-tauglich**:
Eigenschaft einer Gerätefamilie, die wir geprüft haben und für die es bei **Kunden** Hilfe und Gewährleistung gibt. Andere Geräte darf ein **Kunde** nutzen, aber ohne Zusage.
_Avoid_: kompatibel, unterstützt, zertifiziert

**Einrichtung**:
Der einmalige Termin, bei dem wir die **Homi-Box** beim **Kunden** aufstellen und seine **Zuhause-Beschreibung** schreiben. Das Hinzufügen eines einzelnen **Satelliten** ist keine Einrichtung, sondern eine **Kopplung**.
_Avoid_: Installation, Onboarding, Setup

**Ruhebild**:
Was ein Wand-Tablet zeigt, wenn niemand es benutzt: Homis Gesicht, die Uhrzeit und nur die **Hinweise**, die gerade zählen.
_Avoid_: Bildschirmschoner, Screensaver, Startseite

**Hinweis**:
Eine kurze Mitteilung von Homi im **Ruhebild**, etwa dass die Wäsche fertig ist. Persönliche Hinweise erscheinen nur in **privaten Räumen**. Nur dringende Hinweise wie Wasser oder Rauch spricht Homi auch aus, auf allen Tablets und auch nachts.
_Avoid_: Benachrichtigung, Notification, Meldung

**Vorschlag**:
Eine Idee von Homi, was im **Zuhause** getan werden könnte. Sie erscheint im **Ruhebild** zum Annehmen oder Ablehnen. Anders als ein **Hinweis** will ein Vorschlag eine Entscheidung. Angenommen führt Homi ihn mit den Rechten der **Rolle** des Tablets aus. Schlösser, Garage und Alarm kommen in Vorschlägen nicht vor. Abgelehnt kommt er 30 Tage nicht wieder. Persönliche Vorschläge erscheinen nur in **privaten Räumen**.
_Avoid_: Tipp, Empfehlung, Hinweis

**Privater Raum**:
Ein Raum, in dem Homi persönliche **Hinweise** wie Termine zeigen darf, etwa Büro oder Schlafzimmer. Alle anderen Räume sind Gemeinschaftsräume, in denen auch **Gäste** stehen können.
_Avoid_: Privatzimmer, geschützter Bereich

**Kopplung**:
Der Vorgang, mit dem ein neuer **Satellit** zu einer **Homi-Box** dazukommt und seinen Raum bekommt. Bei der **Einrichtung** machen wir sie zusammen mit dem **Kunden**, später kann er sie allein.
_Avoid_: Einrichtungsassistent, Pairing, Setup

**Einführung**:
Die kurze Vorstellung beim ersten Start eines **Satelliten**, in der Homi den **Bewohnern** zeigt, wie man mit ihm spricht und was er kann.
_Avoid_: Tutorial, Onboarding, Hilfe

**Satellit**:
Ein Gerät in einem Raum, über das Menschen mit Homi sprechen. Ein Wand-Tablet zeigt dazu Homis Gesicht, ein kleiner Sprach-Satellit hat keinen Bildschirm.
_Avoid_: Tablet (als Oberbegriff), Lautsprecher, Endgerät

**Kundenzugang**:
Der Zugang eines **Kunden** zu seiner **Homi-Box**, mit dem er alles bedienen, aber Homi selbst nicht verstellen kann.
_Avoid_: Benutzerkonto, Login

**Kunden-PIN**:
Die Geheimzahl des **Kunden**, mit der er an einem Wand-Tablet eine **Kopplung** freigibt. Sie wird bei der **Einrichtung** festgelegt.
_Avoid_: Passwort, Code, Kopplungscode

**Admin-Zugang**:
Der volle Zugang zu einer **Homi-Box**, den wir halten.
_Avoid_: Root, Superuser

**Fernzugang**:
Der Weg, über den wir aus der Ferne auf eine **Homi-Box** kommen. Er ist nur offen, wenn der **Kunde** ihn freigibt.
_Avoid_: Fernwartung, Remote, VPN

**Lizenzsauber**:
Eigenschaft eines Bestandteils, den wir in einer **Homi-Box** an **Kunden** weitergeben dürfen. Was nur privat oder nichtkommerziell freigegeben ist, ist nicht lizenzsauber.
_Avoid_: legal, erlaubt, frei
