"""Run a locally scoped warm-cache experiment and preserve its evidence."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import csv
import http.client
import json
import os
import platform
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / 'tmp' / 'perf' / datetime.now().strftime('%Y%m%d-%H%M%S-verified-warm')
RUN.mkdir(parents=True, exist_ok=False)
JAVA = Path.home() / '.jdks/ms-17.0.18/bin/java.exe'
JMETER = ROOT / 'apache-jmeter-5.6.3/bin/ApacheJMeter.jar'
SHORT = 'nurl.ink:8003/2G1z5v'
ORIGIN = 'https://codetop.cc/home'
KEY = 'short-link:goto:' + SHORT
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def save(name, obj):
    (RUN / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def redis_command(*args):
    with socket.create_connection(('127.0.0.1', 6379), timeout=5) as conn:
        encoded = [str(a).encode() for a in args]
        request = b'*' + str(len(encoded)).encode() + b'\r\n'
        request += b''.join(b'$' + str(len(a)).encode() + b'\r\n' + a + b'\r\n' for a in encoded)
        conn.sendall(request)
        with conn.makefile('rb') as stream:
            head = stream.readline().rstrip(b'\r\n')
            if head.startswith(b':'):
                return int(head[1:])
            if head.startswith(b'$'):
                size = int(head[1:])
                return None if size < 0 else stream.read(size).decode('utf-8')
            raise RuntimeError('Unexpected Redis response: ' + repr(head))


def cache_state():
    return {'key': KEY, 'value': redis_command('GET', KEY), 'ttl_ms': redis_command('PTTL', KEY)}


def metric(name, tags=()):
    url = 'http://127.0.0.1:8003/actuator/metrics/' + name
    if tags:
        url += '?' + urllib.parse.urlencode([('tag', tag) for tag in tags])
    try:
        with opener.open(url, timeout=10) as response:
            body = json.load(response)
        count = sum(item['value'] for item in body['measurements'] if item['statistic'] == 'COUNT')
        return {'count': count, 'registered': True, 'response': body}
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        return {'count': 0, 'registered': False, 'http_status': 404}


def snapshot():
    values = {
        'normal_cache_hit': metric('short.link.cache.hit', ('cache_type:normal',)),
        'null_cache_hit': metric('short.link.cache.hit', ('cache_type:null',)),
        'database_fallback': metric('short.link.database.fallback'),
        'message_send_failure': metric('short.link.message.send.failure'),
    }
    return {'captured_at': datetime.now().isoformat(), 'metrics': values}


def counts(snap):
    return {key: value['count'] for key, value in snap['metrics'].items()}


tree = ET.parse(ROOT / '压测1.jmx')
plan = tree.getroot()
plan.find('.//ThreadGroup').set('testname', '缓存命中验证-100线程-60秒')
for key, value in {
    'ThreadGroup.num_threads': '${__P(threads,100)}',
    'ThreadGroup.ramp_time': '${__P(ramp,10)}',
    'ThreadGroup.duration': '${__P(duration,60)}',
    'LoopController.loops': '${__P(loops,-1)}',
}.items():
    node = plan.find(f'.//*[@name="{key}"]')
    node.tag = 'stringProp'
    node.text = value
sampler = plan.find('.//HTTPSamplerProxy')
for key in ('HTTPSampler.follow_redirects', 'HTTPSampler.auto_redirects', 'HTTPSampler.image_parser'):
    node = sampler.find(f'./*[@name="{key}"]')
    if node is None:
        node = ET.SubElement(sampler, 'boolProp', name=key)
    node.text = 'false'
sampler_children = None
for parent in plan.iter('hashTree'):
    children = list(parent)
    for index, child in enumerate(children[:-1]):
        if child is sampler:
            sampler_children = children[index + 1]
assert sampler_children is not None
assertion = ET.SubElement(sampler_children, 'ResponseAssertion', guiclass='AssertionGui',
                          testclass='ResponseAssertion', testname='Location必须指向预期长链接', enabled='true')
patterns = ET.SubElement(assertion, 'collectionProp', name='Asserion.test_strings')
ET.SubElement(patterns, 'stringProp', name='expected-location').text = 'Location: ' + ORIGIN
ET.SubElement(assertion, 'stringProp', name='Assertion.test_field').text = 'Assertion.response_headers'
ET.SubElement(assertion, 'boolProp', name='Assertion.assume_success').text = 'false'
ET.SubElement(assertion, 'intProp', name='Assertion.test_type').text = '16'
ET.SubElement(sampler_children, 'hashTree')
ET.indent(tree, space='  ')
PLAN = RUN / 'warm-cache.jmx'
tree.write(PLAN, encoding='utf-8', xml_declaration=True)
save('environment.json', {'captured_at': datetime.now().isoformat(), 'os': platform.platform(),
     'logical_cpus': os.cpu_count(), 'java': str(JAVA), 'target': SHORT, 'expected_location': ORIGIN,
     'threads': 100, 'ramp_seconds': 10, 'duration_seconds': 60,
     'layout': 'JMeter, application and middleware run on the same Windows computer',
     'scope': 'redirect response plus normal request-path statistics collection/MQ submission; no target-site fetch'})

print('Run directory:', RUN, flush=True)
with opener.open('http://127.0.0.1:8003/actuator/health', timeout=10) as response:
    assert json.load(response)['status'] == 'UP'
conn = http.client.HTTPConnection('127.0.0.1', 8003, timeout=10)
conn.request('GET', '/2G1z5v', headers={'Host': 'nurl.ink:8003', 'User-Agent': 'shortlink-proof/1.0'})
response = conn.getresponse()
preheat = {'status': response.status, 'location': response.getheader('Location'), 'headers': response.getheaders()}
response.read(); conn.close()
save('preheat.json', preheat)
assert preheat['status'] == 302 and preheat['location'] == ORIGIN, preheat

base_command = [str(JAVA), '-Xms256m', '-Xmx1g', '-Dfile.encoding=UTF-8', '-jar', str(JMETER)]
smoke_command = base_command + ['-n', '-t', str(PLAN), '-Jthreads=1', '-Jramp=0', '-Jloops=1',
    '-Jduration=10', '-l', str(RUN / 'smoke.jtl'), '-j', str(RUN / 'smoke.log')]
with (RUN / 'smoke-console.log').open('w', encoding='utf-8') as output:
    smoke = subprocess.run(smoke_command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
assert smoke.returncode == 0, 'JMeter smoke process failed'
with (RUN / 'smoke.jtl').open(encoding='utf-8-sig', newline='') as stream:
    smoke_rows = list(csv.DictReader(stream))
assert len(smoke_rows) == 1 and smoke_rows[0]['success'].lower() == 'true', smoke_rows
print('Single-request smoke passed, including 302 and Location assertions.', flush=True)

cache_before = cache_state()
save('cache-before.json', cache_before)
assert cache_before['value'] == ORIGIN
assert cache_before['ttl_ms'] == -1 or cache_before['ttl_ms'] > 90000, 'Cache TTL too short for controlled warm test'
quiet = snapshot(); save('quiet-check.json', quiet)
time.sleep(1)
before = snapshot(); save('metrics-before.json', before)
for name in ('normal_cache_hit', 'null_cache_hit', 'database_fallback'):
    assert counts(quiet)[name] == counts(before)[name], 'Other redirect traffic detected before test'
print('Baseline:', json.dumps(counts(before)), flush=True)

load_command = base_command + ['-n', '-t', str(PLAN), '-l', str(RUN / 'results.jtl'),
    '-j', str(RUN / 'jmeter.log'), '-Jjmeter.save.saveservice.output_format=csv',
    '-Jjmeter.save.saveservice.print_field_names=true']
save('commands.json', {'smoke': smoke_command, 'load': load_command})
print('Starting 100-thread / 60-second load test.', flush=True)
with (RUN / 'load-console.log').open('w', encoding='utf-8') as output:
    load = subprocess.run(load_command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
after = snapshot(); save('metrics-after.json', after)
cache_after = cache_state(); save('cache-after.json', cache_after)
assert load.returncode == 0, 'JMeter load process failed; evidence retained'

samples = 0; failed = 0; codes = Counter(); earliest = None; latest = 0
max_threads = 0; total_elapsed = 0; failure_examples = []
with (RUN / 'results.jtl').open(encoding='utf-8-sig', newline='') as stream:
    for row in csv.DictReader(stream):
        samples += 1
        codes[row['responseCode']] += 1
        success = row['success'].lower() == 'true'
        failed += not success
        if not success and len(failure_examples) < 5:
            failure_examples.append(row)
        start = int(row['timeStamp']); elapsed = int(row['elapsed'])
        earliest = start if earliest is None else min(earliest, start)
        latest = max(latest, start + elapsed); total_elapsed += elapsed
        max_threads = max(max_threads, int(row.get('allThreads') or 0))
delta = {name: counts(after)[name] - counts(before)[name] for name in counts(before)}
checks = {'has_samples': samples > 0, 'all_responses_302': codes == {'302': samples},
    'all_302_and_location_assertions_passed': failed == 0,
    'normal_cache_hits_equal_samples': delta['normal_cache_hit'] == samples,
    'zero_database_fallback': delta['database_fallback'] == 0,
    'zero_null_cache_hits': delta['null_cache_hit'] == 0,
    'cache_mapping_still_correct': cache_after['value'] == ORIGIN,
    'counters_not_reset': all(value >= 0 for value in delta.values())}
duration = (latest - earliest) / 1000 if samples else 0
summary = {'samples': samples, 'failed': failed, 'response_codes': dict(codes),
    'sample_span_seconds': duration, 'requests_per_second': samples / duration if duration else 0,
    'mean_ms': total_elapsed / samples if samples else None, 'max_active_threads': max_threads,
    'before': counts(before), 'after': counts(after), 'delta': delta, 'checks': checks,
    'warm_cache_proof_passed': all(checks.values()), 'failure_examples': failure_examples}
save('verification.json', summary)
print('After:', json.dumps(counts(after)), flush=True)
print('Delta:', json.dumps(delta), flush=True)
print('Checks:', json.dumps(checks), flush=True)

print('Generating HTML report from retained results.jtl.', flush=True)
report_command = base_command + ['-g', str(RUN / 'results.jtl'), '-o', str(RUN / 'report'),
                               '-j', str(RUN / 'report-generator.log')]
with (RUN / 'report-console.log').open('w', encoding='utf-8') as output:
    report = subprocess.run(report_command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
summary['report_generated'] = report.returncode == 0
if report.returncode == 0:
    statistics = json.loads((RUN / 'report/statistics.json').read_text(encoding='utf-8'))['Total']
    summary['report_statistics'] = statistics
save('verification.json', summary)

rows = '\n'.join(f"| {name} | {counts(before)[name]:,.0f} | {counts(after)[name]:,.0f} | {delta[name]:,.0f} |" for name in delta)
stats = summary.get('report_statistics', {})
text = f'''# 缓存命中场景：完整验证记录

时间：{datetime.now().isoformat()}

## 目标与测试条件

验证预填映射后，短链跳转请求全部从正常缓存取得映射，且未进入跳转回源分支。
本机单实例；100 线程，10 秒逐步启动，持续 60 秒（包含启动阶段）；不跟随重定向。
目标为 `{SHORT}`；预期 Location 为 `{ORIGIN}`。
未修改业务源码、数据库数据或 Redis 缓存策略；预热通过真实 GET 请求完成。

## 执行顺序

1. 检查后端健康状态。
2. 单次 GET 验证状态码和 Location，并预热缓存。
3. 用同一 JMX 的单线程模式验证每次请求的两个断言都生效。
4. 直接读取 Redis 映射和剩余 TTL，确认覆盖测试时长。
5. 检查一秒安静窗口后，记录 Micrometer 基线。
6. 非 GUI 模式运行负载，保存原始 JTL。
7. 负载进程结束立即记录指标，核对缓存和指标增量。
8. 从 JTL 生成 HTML 报告。

## 本轮结果

- 请求数：{samples:,}；失败数：{failed:,}；最大活跃线程：{max_threads}。
- 实际采样跨度：{duration:.3f} 秒。
- 平均吞吐量：{summary['requests_per_second']:.2f} 次/秒。
- 平均响应时间：{summary['mean_ms']:.2f} ms；P99：{stats.get('pct3ResTime', '报告生成失败')} ms。
- 缓存命中证据核验：{'通过' if summary['warm_cache_proof_passed'] else '未全部通过，请查看 verification.json'}。

| 指标 | 压测前累计值 | 压测后累计值 | 本轮增量 |
| --- | ---: | ---: | ---: |
{rows}

## 解释与边界

normal_cache_hit 对应 cache_type=normal；database_fallback 是跳转回源次数，不是 SQL 条数。
Counter 只有在相关分支首次执行时才注册。端点返回 404 的指标记作“尚未注册，计数为零”；原始 HTTP 状态保存在快照中，连接或鉴权错误不会被当零处理。
缓存命中增加量与样本数相等、回源和空值缓存增量均为零，加上逐次 302/Location 断言，用于支持本轮缓存命中结论。
指标是应用全局计数而非按短链隔离；安静窗口排除了起跑前明显并发流量，但不能证明测试期间绝无外部请求。使用者不应在本轮同时手工点击短链。
统计消费者仍然写数据库；缓存命中不等于整个系统没有数据库操作。
异步发送失败增量为 {delta['message_send_failure']:,.0f}；即使为零，也不能证明统计消费全部完成或消息端到端不丢失。
这是一轮本机固定负载测试，包含跳转请求侧的统计采集和消息提交开销，不能据此宣称最大容量、长期稳定性或线上 SLA。
本轮额外增加了 Location 断言，不能将其与旧版仅校验 302 的结果解释为完全同条件对照。

## 留存文件

- warm-cache.jmx：本轮计划（保留原始压测1.jmx）。
- smoke.jtl、smoke-console.log：单次双断言验证。
- preheat.json、cache-before.json、cache-after.json：准备条件与缓存状态。
- quiet-check.json、metrics-before.json、metrics-after.json：指标原始读数。
- results.jtl：每次请求的实际结果。
- verification.json：增量、验证条件与结果。
- report/index.html、report/statistics.json：报告。
- commands.json、environment.json、各阶段日志：执行参数与环境。
'''
(RUN / '实验说明.md').write_text(text, encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
print('Experiment record:', RUN / '实验说明.md', flush=True)
assert summary['warm_cache_proof_passed'], 'Warm-cache evidence did not reconcile; inspect artifacts'
assert summary['report_generated'], 'Report generation failed; raw evidence retained'
