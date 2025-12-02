#!/usr/bin/env python3
# Part of Odoo. See LICENSE file for full copyright and licensing details.
#
# odoo-mailgate
#
# This program will read an email from stdin and forward it to odoo. Configure
# a pipe alias in your mail server to use it, postfix uses a syntax that looks
# like:
#
# email@address: "|/home/odoo/src/odoo-mail.py"
#
# while exim uses a syntax that looks like:
#
# *: |/home/odoo/src/odoo-mail.py

# Dev Note exit codes should comply with https://www.unix.com/man-page/freebsd/3/sysexits/
# see http://www.postfix.org/aliases.5.html, output may end up in bounce mails
EX_USAGE = 64
EX_NOUSER = 67
EX_NOHOST = 68
EX_UNAVAILABLE = 69
EX_SOFTWARE = 70
EX_TEMPFAIL = 75
EX_NOPERM = 77
EX_CONFIG = 78


import sys

try:
    import traceback
    import xmlrpc.client as xmlrpclib
    import socket
    from argparse import ArgumentParser
except ImportError as e:
    sys.stderr.write('%s\n' % e)
    sys.exit(EX_SOFTWARE)


def postfix_exit(exit_code=EX_SOFTWARE, message=None, debug=False):
    try:
        if debug:
            traceback.print_exc(None, sys.stderr)
        if message:
            sys.stderr.write(message)
    except Exception:
        pass  # error handling failed, exit
    finally:
        sys.exit(exit_code)


def main():
    parser = ArgumentParser(description='Odoo mail gateway')
    parser.add_argument(
        '-d',
        '--database',
        dest='database',
        help='Odoo database name (default: %(default)s)',
        default='odoo',
    )
    parser.add_argument(
        '-u',
        '--userid',
        dest='userid',
        help='Odoo user id to connect with (default: %(default)s)',
        default=1,
        type=int,
    )
    parser.add_argument(
        '-p',
        '--password',
        dest='password',
        help='Odoo user password (default: %(default)s)',
        default='admin',
    )
    parser.add_argument(
        '--host',
        dest='host',
        help='Odoo host (default: %(default)s)',
        default='localhost',
    )
    parser.add_argument(
        '--port',
        dest='port',
        help='Odoo port (default: %(default)s)',
        default=8069,
        type=int,
    )
    parser.add_argument(
        '--proto',
        dest='protocol',
        help='Protocol to use (default: %(default)s), http or https',
        default='http',
    )
    parser.add_argument(
        '--debug',
        dest='debug',
        action='store_true',
        help='Enable debug (may lead to stack traces in bounce mails)',
        default=False,
    )
    parser.add_argument(
        '--retry-status',
        dest='retry',
        action='store_true',
        help='Send temporary failure status code on connection errors.',
        default=False,
    )

    args = parser.parse_args()

    if args.protocol not in ['http', 'https']:
        sys.stderr.write('unknown protocol: %s\n' % args.protocol)
        sys.exit(EX_USAGE)

    try:
        msg = sys.stdin.buffer.read()
        models = xmlrpclib.ServerProxy(
            '%s://%s:%s/xmlrpc/2/object'
            % (args.protocol, args.host, args.port),
            allow_none=True,
        )
        models.execute_kw(
            args.database,
            args.userid,
            args.password,
            'mail.thread',
            'message_process',
            [False, xmlrpclib.Binary(msg)],
            {},
        )
    except xmlrpclib.Fault as e:
        if e.faultString == 'Access denied' and e.faultCode == 3:
            postfix_exit(EX_NOPERM, debug=False)
        elif (
            'database' in e.faultString
            and 'does not exist' in e.faultString
            and e.faultCode == 1
        ):
            postfix_exit(
                EX_CONFIG,
                'database does not exist: %s\n' % args.database,
                args.debug,
            )
        elif 'No possible route' in e.faultString and e.faultCode == 1:
            postfix_exit(
                EX_NOUSER, 'alias does not exist in odoo\n', args.debug
            )
        else:
            postfix_exit(EX_SOFTWARE, 'xmlrpclib.Fault\n', args.debug)
    except (socket.error, socket.gaierror) as e:
        postfix_exit(
            exit_code=EX_TEMPFAIL if args.retry else EX_NOHOST,
            message='connection error: %s: %s (%s)\n'
            % (e.__class__.__name__, e, args.host),
            debug=args.debug,
        )
    except Exception:
        postfix_exit(EX_SOFTWARE, '', args.debug)


try:
    if __name__ == '__main__':
        main()
except Exception:
    # Handle all unhandled exceptions to prevent postfix from sending
    # a bounce mail that includes the invoked command with args which
    # may include the password for the odoo user.
    postfix_exit(EX_SOFTWARE, '', True)
