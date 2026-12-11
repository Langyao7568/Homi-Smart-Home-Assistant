import sys
sys.path.insert(0, sys.argv[1])
import waechter as w
for t in ["You", "Thanks for watching!", "Homi", "Homi?", "Saugi und Saros", "Sonos", "Dyson", "Saugi", "Homi, Saugi.", "Dyson aus", "Sonos an", "Saugi saugen", "Homi, mach das Licht an", "Saros, komm zurück", "Dyson, Sonos, Licht an", "Büro, Bad, Küche, Flur", "Büro, Bad, Küche, Flur an", "Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an.", "Licht im Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an. Dyson, Luftbefeuchter", "Untertitelung des ZDF für funk, 2017", "Danke", "Thank you very much.", "Bis zum nächsten Mal.", "Tschüss."]:
    print("  %-5s %r" % (w.ist_halluzination(t), t))
