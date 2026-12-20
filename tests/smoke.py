"""Exercise a released ANI-RSS JAR twice using a temporary config and a local OpenList fixture."""
import argparse
import base64
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen


class OpenList(BaseHTTPRequestHandler):
    files = {'/anime/.ani-rss-openlist-old': ['01.mkv'], '/anime/Archive': []}
    submissions = []
    unexpected = []
    offline_tools = ['SimpleHttp', 'GuangYaPan', 'PikPak']

    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        data = {}
        if self.path == '/api/me':
            assert self.headers.get('Authorization') == 'local-test'
        elif self.path == '/api/fs/get':
            assert json.loads(payload)['path'] == '/anime/Archive'
            data = {'provider': 'GuangYaPan'}
        elif self.path.startswith('/api/public/offline_download_tools?'):
            assert parse_qs(urlparse(self.path).query)['path'][0] in ('/anime/Archive', '/anime/')
            data = self.offline_tools
        elif self.path == '/api/fs/list':
            names = self.files.get(json.loads(payload)['path'], [])
            data = {'content': [{'name': name, 'size': 100, 'is_dir': False} for name in names]}
        elif self.path == '/api/fs/batch_rename':
            op = json.loads(payload)
            change, = op['rename_objects']
            names = self.files[op['src_dir']]
            names.remove(change['src_name'])
            names.append(change['new_name'])
        elif self.path == '/api/fs/move':
            op = json.loads(payload)
            name, = op['names']
            self.files[op['src_dir']].remove(name)
            self.files[op['dst_dir']].append(name)
        elif self.path.startswith('/api/task/offline_download/info?tid='):
            data = {'id': self.path.split('=')[-1], 'state': 1, 'progress': 42, 'total_bytes': 100}
        elif self.path == '/api/fs/add_offline_download':
            job = json.loads(payload)
            if job['tool'] in ('123Pan', 'GuangYaPan'):
                self.files[job['path']] = ['01.mkv']
            self.submissions.append(job)
            data = {'tasks': [{'id': 'collection'}]}
        elif self.path in ('/api/task/offline_download/done', '/api/task/offline_download/undone'):
            data = []
        elif self.path != '/api/fs/mkdir':
            self.unexpected.append(self.path)
            self.send_error(404)
            return
        response = json.dumps({'code': 200, 'data': data}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    do_GET = do_POST


def exercise(directory, host, openlist_url, extended, dynamic, attempt, live_options):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    headers = {'Content-Type': 'application/json'}

    def post(path, body=None):
        request = Request(f'http://127.0.0.1:{port}/api/{path}', json.dumps(body).encode(), headers)
        with urlopen(request, timeout=10) as response:
            result = json.load(response)
        assert result['code'] == 200, (path, result.get('message'))
        return result.get('data')

    log = directory / 'host.log'
    with log.open('w') as output:
        jvm_options = ['-Dopenlist.timeout=91', '-Dopenlist.retries=7'] if dynamic and not live_options else []
        process = subprocess.Popen(['java', *jvm_options, '-jar', host, '--server.address=127.0.0.1',
                                    f'--server.port={port}'],
                                   cwd=directory, env=dict(os.environ, CONFIG=str(directory / 'config')),
                                   stdout=output, stderr=subprocess.STDOUT)
    try:
        for _ in range(150):
            if 'version ' in log.read_text():
                break
            if process.poll() is not None:
                raise RuntimeError('Host exited during startup')
            time.sleep(.2)
        assert '注册下载器插件 OpenList' in log.read_text()
        headers['Authorization'] = post('login', {'username': 'admin', 'password': hashlib.md5(b'admin').hexdigest()})
        assert post('downloadTools').count('OpenList') == 1
        config = post('config')
        assert config['downloadToolType'] == 'OpenList'
        post('downloadLoginTest', config)
        if live_options:
            tools = ['GuangYaPan', 'PikPak'] if attempt == 0 else ['PikPak']
            OpenList.offline_tools = ['SimpleHttp', *tools]
            assert post('downloadFieldOptions', config) == {'openlistProvider': OpenList.offline_tools}
        tasks = {task['id']: task for task in post('torrentsInfos')}
        assert tasks['active']['progress'] == 42, tasks
        assert tasks['archive']['progress'] == 100, tasks
        assert OpenList.files['/anime/Archive'] == ['Test E01.mkv']
        if dynamic:
            plugin_info, = [entry for entry in post('downloadPlugins') if entry['id'] == 'OpenList']
            assert [field['key'] for field in plugin_info['params']['fields']] == [
                'openlistHost', 'openlistToken', 'openlistProvider', 'openlistTimeout', 'openlistRetries']
            defaults = {field['key']: field['default'] for field in plugin_info['params']['fields'] if 'default' in field}
            assert defaults == {'openlistProvider': 'auto', 'openlistTimeout': 60, 'openlistRetries': 5}
            provider, = [field for field in plugin_info['params']['fields'] if field['key'] == 'openlistProvider']
            assert provider['liveOptions'] == ['auto']
            assert {'label': '自动识别', 'value': 'auto'} in provider['options']
            assert {option['value'] for option in provider['options']} == {
                'auto', '115 Open', '115 Cloud', '123 Open', '123Pan', 'PikPak', 'GuangYaPan',
                'Thunder', 'ThunderX', 'ThunderBrowser', 'aria2', 'qBittorrent', 'Transmission', 'SimpleHttp'}
            fields = {'openlistHost': openlist_url, 'openlistToken': 'local-test',
                      'openlistProvider': '123Pan', 'openlistTimeout': 120, 'openlistRetries': 0}
            saved_fields = {'OpenList': fields} if live_options else fields
            if attempt == 0:
                if not live_options:
                    # Reproduce the stock form's default-fill and save round trip.
                    params = config['downloadPluginParams']
                    for key, default in defaults.items():
                        params.setdefault(key, default)
                    expected = {'openlistProvider': '115 Open', 'openlistTimeout': 91, 'openlistRetries': 7}
                    assert {key: params[key] for key in defaults} == expected, params
                    post('setConfig', config)
                    config = post('config')
                    assert {key: config['downloadPluginParams'][key] for key in defaults} == expected
                config['downloadPluginParams'] = saved_fields
                config['downloadToolHost'] = 'http://127.0.0.1:1'
                config['downloadToolPassword'] = 'obsolete-token'
                post('downloadLoginTest', config)
                post('setConfig', config)
            else:
                assert config['downloadPluginParams'] == saved_fields
        if extended:
            assert tasks['active']['startTime'] == 1000000
            assert post('downloadPlugins')['OpenList']['params']['fields'][0]['key'] == 'provider'
            if attempt == 0:
                assert config['downloadPluginParams']['OpenList']['provider'] == '123Pan'
                config['downloadPluginParams']['OpenList']['provider'] = 'PikPak'
                post('setConfig', config)
                torrent = b'd4:infod6:lengthi100e4:name6:01.mkv6:pieces20:00000000000000000000ee'
                post('startCollection', {'torrent': base64.b64encode(torrent).decode(), 'ani': {
                    'title': 'Test', 'subgroup': 'Test', 'season': 1, 'offset': 0, 'ova': True,
                    'customDownloadPathTemplate': '/anime/Test', 'match': [], 'exclude': [], 'globalExclude': False}})
            else:
                assert config['downloadPluginParams']['OpenList']['provider'] == 'PikPak'
                assert 'collection' in tasks
                assert post('deleteDownloadTasks', ['active'])['deleted'] == ['active']
                assert {t['id'] for t in post('torrentsInfos')} == {'archive', 'collection'}
            assert [job['tool'] for job in OpenList.submissions] == ['PikPak']
        assert not OpenList.unexpected, OpenList.unexpected
        print('PASS', 'extended' if extended else 'stock', 'restart' if attempt else 'first launch')
    except Exception:
        for line in log.read_text().splitlines():
            if 'ERROR' in line or 'Exception' in line or 'Error:' in line:
                print(line[:240])
        raise
    finally:
        process.terminate()
        process.wait(timeout=30)


def submit_ordinary(host, plugin, directory, port, dynamic):
    with zipfile.ZipFile(host) as jar:
        for entry in jar.namelist():
            if entry.startswith(('BOOT-INF/classes/', 'BOOT-INF/lib/')):
                jar.extract(entry, directory)
    # MavenUtils uses the project version outside Spring.
    (directory / 'pom.xml').write_text('<project><version>4.0.2</version></project>')
    classpath = os.pathsep.join(['BOOT-INF/classes', 'BOOT-INF/lib/*', str(plugin.resolve())])
    source = Path(__file__).resolve().with_name('Ordinary.java')
    for provider in ('GuangYaPan', 'auto', 'default'):
        subprocess.run(['java', '-cp', classpath, str(source), f'http://127.0.0.1:{port}',
                        str(dynamic).lower(), provider],
                       env=dict(os.environ, CONFIG=str(directory / provider)), cwd=directory, check=True, timeout=30)
        assert [job['tool'] for job in OpenList.submissions] == ['GuangYaPan']
        assert OpenList.files['/anime/Archive'] == ['Test E01.mkv']
        OpenList.files['/anime/Archive'].clear()
        OpenList.submissions.clear()
        print(f'PASS ordinary submission ({provider}), rename, move and verification')
    (directory / 'pom.xml').unlink()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('host', type=Path)
    parser.add_argument('--plugin', type=Path, help='Omit to test the extended host with bundled plugin')
    parser.add_argument('--dynamic', action='store_true', help='Exercise the stock v4.0.3+ dynamic form')
    parser.add_argument('--live-options', action='store_true', help='Exercise live choices on the ANI-RSS fork')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp, ThreadingHTTPServer(('127.0.0.1', 0), OpenList) as api:
        openlist_url = f'http://127.0.0.1:{api.server_port}'
        threading.Thread(target=api.serve_forever, daemon=True).start()
        config = Path(temp) / 'config'
        (config / 'cache').mkdir(parents=True)
        if args.plugin:
            submit_ordinary(args.host, args.plugin, Path(temp), api.server_port, args.dynamic)
            (config / 'plugins').mkdir()
            shutil.copy(args.plugin, config / 'plugins/ani-rss-plugin-openlist.jar')
        (config / 'config.v2.json').write_text(json.dumps({
            'downloadToolType': 'OpenList' if args.plugin else 'Alist', 'provider': '123Pan',
            'downloadToolHost': openlist_url, 'downloadToolPassword': 'local-test',
            'downloadToolUsername': '115 Open', 'downloadPathTemplate': '/anime/${title}', 'delete': False}))
        (config / 'cache/openlist-tasks.json').write_text(json.dumps([{
            'id': 'active', 'hash': 'abc', 'name': 'Episode', 'savePath': '/anime/Test',
            'stagingPath': '/anime/Test/.ani-rss-openlist-test', 'submittedAt': 1000000}, {
            'id': 'archive', 'hash': 'def', 'name': 'Test E01', 'savePath': '/anime/Archive',
            'stagingPath': '/anime/.ani-rss-openlist-old', 'submittedAt': 1000000,
            'ordinaryFiles': [{'source': '01.mkv', 'target': 'Test E01.mkv', 'length': 100}]}]))
        for attempt in range(2):
            exercise(Path(temp), args.host.resolve(), openlist_url, not args.plugin, args.dynamic, attempt, args.live_options)
        api.shutdown()


if __name__ == '__main__':
    main()
