ooresults-result-upload
-----------------------

ooresults-result-upload is an Upload plugin for the ooresults software.
The plugin sends the results of an event as an IOF Interface 
Standard 3.0 ResultList via HTTP POST to a remote server.

ooresults-result-upload requires Python 3.11 or later and is licensed
under the GNU Affero General Public License, Version 3.


Configuration
-------------

The optional [Upload] section of the ooresults software configuration
file allows you to send the results of an event to another server
using the "url", "token", and "name" keys:

.. code-block::

   [Upload]
   url = https://cup.example.org/import.php
   token = <geheimer Schlüssel>
   name = Example Cup


If <url> and <token> are defined, the "Upload ..." button appears in the Entries tab, and
an "Upload to <name>" entry appears in the upload dialog.
When this entry is selected, the results of the selected event are sent as an
IOF Interface Standard 3.0 ResultList via HTTP POST to the specified URL.
The value of "token" is included in the header as "X-Upload-Token".

If <name> is missing, the computer name from <url> is displayed.

.. note::

   <url> must begin with https:// so that the token is not transmitted unencrypted
   (Exception: localhost). Redirects (e.g. from http:// to https://) are not supported.
