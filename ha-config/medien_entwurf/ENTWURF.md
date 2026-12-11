# Entwurf: Medien für Homi (noch nicht angelegt)

## 1. Skript `script.homi_fernseher_app` – „Starte Netflix/YouTube am Fernseher“
Feld `app`: `netflix` oder `youtube`.
1. Abbruch mit Antwort „Nachts starte ich den Fernseher nicht.“, wenn `input_boolean.homi_ruhemodus` an ist oder 0–6 Uhr.
2. Ist `media_player.wohnzimmer_fernsi_ue65ru7379uxzg` aus: `media_player.turn_on` (löst die vorhandene WoL-Automation aus), bis 40 s warten, bis er `on` ist. Sonst Antwort „Der Fernseher reagiert nicht.“
3. `media_player.play_media`, `media_content_type: app`, ID Netflix `3201907018807` bzw. YouTube `111299001912`.
Grenze: nur App-Start, keine Suche nach Filmen/Videos.

## 2. Skript `script.homi_musik_spielen` – „Spiel Musik (im Schlafzimmer)“
Erst nach Spotify-Einrichtung. Feld `playlist` (optional).
1. Gleiche Nachtsperre wie oben („Nachts spiele ich keine Musik.“).
2. Spotify-Wiedergabe auf Sonos Schlafzimmer verlegen (`select_source`), Lautstärke auf höchstens 30 % setzen.
3. Gewählte Lieblings-Playlist (bzw. genannte Playlist aus deinen Playlists) abspielen.

## 3. Ohne neues Skript (eingebaute Befehle)
„Pause“, „Weiter“, „Nächstes Lied“, „Lauter/Leiser“, „Lautstärke auf 20 %“ über Sonos. Sonos Schlafzimmer und Spotify für Assist freigeben.

## 4. Schutz
- Wächter (PC 2): Ruhemodus lässt Medien schon heute nur pausieren; Skripte, Fortsetzen und Lauter sind nachts gesperrt (bestehende Erlaubtliste). Neu: `HassSetVolume` über 60 % wird tagsüber auf 60 % gekappt; nachts auf höchstens 20 %, aber nur leiser.
- HA-Automation `homi_medien_nachtgrenze`: Im Ruhemodus wird Sonos Schlafzimmer über 20 % sofort auf 20 % gesetzt (deckt lokale Befehle ab, die nicht durch den Wächter laufen).
- Beide Skripte haben zusätzlich die Nachtsperre selbst (doppelt hält besser).

## 5. Tests (nach Ankündigung, nicht nach 22 Uhr)
- Musik: „Hey Homi, spiel Musik im Schlafzimmer“ → leise, dann „Pause“.
- Fernseher: „Hey Homi, starte YouTube am Fernseher“ → nur nach deinem Okay im Moment selbst.
