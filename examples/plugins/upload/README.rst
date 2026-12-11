ooresults-result-upload
---------------------

ooresults-result-upload ist ein Upload-Plugin für ooresults.
Das Plugin sendet die Ergebnisse eines Wettkampfes als IOF Interface Standard 3.0 ResultList
per HTTP POST an einen Remote-Server.

ooresults-result-upload benötigt Python 3.10+ und ist unter der GNU AFFERO GENERAL PUBLIC LICENSE, Version 3, lizenziert.

Konfiguration
-------------

Die Konfiguration des Plugins erfolgt über einen Eintrag im Konfigurationsfile der ooresults Software.

[Upload]url, [Upload]token und [Upload]name

Der optionale Abschnitt [Upload] ermöglicht es, die Ergebnisse eines Wettkampfes
mit einem Klick an einen anderen Server zu senden, z.B. an die Webseite einer Laufserie:

.. code-block::

   [Upload]
   url = https://www.old-oc-muenchen.de/cup_import.php
   token = <geheimer Schlüssel>
   name = Munich O-Cup

Ist url gesetzt, erscheint im Tab Entries der Button "Upload to <name> ...".
Er sendet die Ergebnisse des ausgewählten Wettkampfes als
IOF Interface Standard 3.0 ResultList (wie Export "IOF Interface Standard 3.0 Result List")
per HTTP POST an url. Der token wird im Header "X-Upload-Token" mitgesendet.
Fehlt name, wird der Rechnername aus url angezeigt.

Der empfangende Server antwortet mit einem JSON-Objekt, z.B.
``{"ok": true, "message": "52 Ergebnisse empfangen", "review_url": "https://..."}``.
message wird angezeigt, review_url (optional) als Link zur Prüfung der Daten.

.. note::

   url muss mit https:// beginnen, damit der token nicht unverschlüsselt übertragen wird
   (Ausnahme: localhost). Weiterleitungen (z.B. von http:// auf https://) werden nicht verfolgt.

