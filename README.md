Port of https://github.com/odoo/odoo/blob/19.0/addons/mail/static/scripts/odoo-mailgate.py to python3.

Test run
```bash
./generate-test-mail.sh alice@example.com odoo-leads@example.com | ./odoo-mailgate-python3.py -u 2 -p xxxxxxxxxxxxxxxxxxxxx --debug
```
