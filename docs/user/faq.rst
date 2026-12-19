Häufige Fragen
--------------

**Bei zwei Wettkämpfen einer Wettkampfserie wurde der Name einer Läuferin unterschiedlich**
**geschrieben. Im Gesamtergebnis erscheint die Läuferin mehrfach und die Einzelergebnisse sind**
**nicht zu einem Gesamtergebnis zusammengefasst. Was ist zu tun?**

   Wurde eine Läuferin in einem Wettkampf A z.B. als Annalena Baerbock und in einem Wettkampf B
   als Anna-Lena Baerbock eingetragen, so sind dies für ooresults zwei verschiedene Läuferinnen,
   und es werden im Gesamtergebnis zwei Läuferinnen gelistet.
   
   Ist Annalena Baerbock der korrekte
   Name der Läuferin, so ist sie im Wettkampf B als Annalena Baerbock hinzuzufügen. Anschliessend
   ist im Wettkampf B das Ergebnis von der Läuferin Anna-Lena Baerbock zu entfernen und zur
   Läuferin Annalena Baerbock hinzuzufügen.
   
   Danach kann im Wettkampf B (und in der Competitors-Liste)
   die Läuferin Anna-Lena Baerbock gelöscht werden.
   Im Gesamtergebnis gibt es jetzt nur noch die Läuferin Annalena Baerbock.

|

**Wie kann ein Backup der Daten durchgeführt werden?**

   Sämtliche Daten werden in der sqlite Datenbank-Datei ooresults.sqlite
   im Unterverzeichnis .ooresults des Heimverzeichnis des Benutzers gespeichert.
   
   Nach Beenden des ooresults-server kann die Datei kopiert und z.B. auf einem USB-Stick gespeichert
   werden. Ebenso kann sie als Datenbankdatei auf anderen Rechnern mit einer
   ooresults Installation verwendet werden.

|

**Was bedeutet die Fehlermeldung "Delimiter not recognized" beim Importieren von CSV-Dateien?**

   Die Fehlermeldung besagt, daß das in der CSV-Datei verwendete Spalten-Trennzeichen nicht erkannt
   werden konnte. In solchen Fällen kann versucht werden, mit Hilfe des Python-Pakets clevercsv das
   Spalten-Trennzeichen zu bestimmen.
   
   Das Paket clevercsv kann mit dem Befehl "python -m pip install clevercsv" oder dem Befehl
   "python -m pip install ooresults[dev]" zusätzlich installiert werden.
