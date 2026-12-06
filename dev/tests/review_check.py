"""レビューのお願いの点検（ios-kobo#70）：3回以上遊んで自己ベスト（hiScore）を出した結果の画面だけで APP_REVIEW を1回呼ぶ。
python3 dev/tests/review_check.py（先に node tools/build.mjs）"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[2]
bad = []
def check(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg)
    if not ok: bad.append(msg)
async def run(b, stub, patch):
    ctx = await b.new_context(viewport={'width': 393, 'height': 852})
    await ctx.add_init_script(stub)
    await ctx.route('**/fonts.g*/**', lambda r: r.abort())
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto((ROOT / 'index.html').as_uri()); await pg.wait_for_timeout(400)
    await pg.evaluate("p => __butto.load(Object.assign(__butto.save(), p))", patch)
    await pg.evaluate("__butto.start(0); __butto.sim(900)")
    st = await pg.evaluate("__butto.get().state")
    await pg.wait_for_timeout(1000)
    early = await pg.evaluate("(window.__rev || []).length")
    await pg.wait_for_timeout(2600)
    n = await pg.evaluate("(window.__rev || []).length")
    await ctx.close()
    return st, early, n, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        STUB = "window.__rev=[];window.APP_REVIEW=function(){__rev.push(1)};"
        st, early, n, errs = await run(b, STUB, {'plays': 2, 'hiScore': 0, 'tutDone': True})
        check(st == 'result' and early == 0 and n == 1, f'3回目で自己ベスト：結果の画面が落ち着いてから1回（state {st}・1秒で {early}・3.6秒で {n}）')
        check(not errs, 'エラーなし ' + '; '.join(errs[:2]))
        st, early, n, errs = await run(b, STUB, {'plays': 0, 'hiScore': 0, 'tutDone': True})
        check(n == 0, f'1回目では呼ばない（{n}）')
        st, early, n, errs = await run(b, STUB, {'plays': 9, 'hiScore': 99999999, 'tutDone': True})
        check(n == 0, f'自己ベストでないときは呼ばない（{n}）')
        st, early, n, errs = await run(b, "", {'plays': 9, 'hiScore': 0, 'tutDone': True})
        check(st == 'result' and not errs, 'APP_REVIEW がない（Web の工房）ときもエラーなし ' + '; '.join(errs[:2]))
        await b.close()
asyncio.run(main())
sys.exit(1 if bad else 0)
