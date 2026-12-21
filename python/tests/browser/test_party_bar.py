"""I18: the party bar in the real editor scripts: chips, keys, markers, scope, move and split."""
import pytest
pw = pytest.importorskip('playwright.sync_api')

from test_editor_controls import editor, page  # noqa: F401 - fixture

PARTIES = {'active': 1, 'shared_blank': False, 'list': [
    {'party': 1, 'slot': 1, 'name': 'Heroes', 'colour': '#f5a524', 'labyrinth_size': None,
     'labyrinth_explored': None, 'location': [50, 100], 'map_id': 1, 'map_name': 'M', 'members': [7]},
    {'party': 2, 'slot': 2, 'name': 'Scouts', 'colour': '#22c3e6', 'labyrinth_size': 4,
     'labyrinth_explored': True, 'location': None, 'map_id': 1, 'map_name': 'M', 'members': []}],
    'players': [{'id': 7, 'name': 'Alice', 'party': 1, 'scribe': True}, {'id': 8, 'name': 'Bob', 'party': None, 'scribe': False}]}


def press_until(page, key, condition, attempts=10):
    """Press ``key`` until ``condition`` holds: the editor ignores keys while a reload is busy."""
    for _ in range(attempts):
        page.keyboard.press(key)
        try:
            page.wait_for_function(condition, timeout=1500)
            return
        except pw.Error:
            pass
    raise AssertionError(f"{key!r} had no effect")


def open_fog(page):
    """Open the Parties section (its own sidebar section, between Players and Fog)."""
    page.evaluate("document.getElementById('parties-panel').open=true")


def test_unsplit_campaign_offers_split_only(page):
    state = editor(page)
    open_fog(page)
    pw.expect(page.locator('#party-split')).to_have_text('Split the party')
    assert page.locator('#party-move').is_hidden() and page.locator('#party-markers').is_hidden()
    page.fill('#party-new-name', 'Scouts')
    page.click('#party-split')
    page.wait_for_function("document.getElementById('party-new-name').value===''")
    assert state['posts'][-1] == ('/api/maps/1/parties/split', {'name': 'Scouts'})
    assert not state['errors']


def test_split_campaign_chips_keys_markers_scope_and_move(page):
    state = editor(page)
    urls = []
    page.on('request', lambda r: urls.append(r.url) if r.method == 'POST' else None)
    open_fog(page)
    state['data']['parties'] = PARTIES
    state['data']['fog_version'] += 1
    page.click('#retry-map-load')
    pw.expect(page.locator('.party-chip')).to_have_count(2)
    pw.expect(page.locator('.party-chip').first).to_have_attribute('aria-checked', 'true')
    pw.expect(page.locator('.party-marker')).to_have_count(1)            # only parties with a location here
    assert page.locator('#party-name').input_value() == 'Heroes'
    page.locator('#viewport').focus()
    press_until(page, '2', "document.querySelector('#toast').textContent.includes('active party')")
    assert ('/api/maps/1/parties/active', {'party': 2}) in state['posts']
    page.evaluate("document.getElementById('fog-panel').open=true")
    page.check('#party-scope-all')                                # next to Reveal all and Reset
    page.click('#btn-reveal-all')
    page.wait_for_function("document.querySelector('#toast').textContent.includes('Reveal all')")
    assert any(url.endswith('/api/maps/1/reveal-all?scope=all') for url in urls)
    page.evaluate("document.getElementById('parties-panel').open=true")
    page.click('#party-move')
    page.locator('#viewport').click(position={'x': 200, 'y': 300})
    page.wait_for_function("document.querySelector('#toast').textContent.includes('moved')")
    path, body = state['posts'][-1]
    assert path == '/api/maps/1/parties/1/move' and set(body) == {'x', 'y'}
    assert not state['errors']


def test_party_maps_players_shared_screen_and_following_the_active_party(page):
    import copy
    state = editor(page)
    open_fog(page)
    parties = copy.deepcopy(PARTIES)
    parties['list'][1].update(map_id=5, map_name='Cellar')
    state['data']['parties'] = parties
    state['data']['fog_version'] += 1
    page.click('#retry-map-load')
    pw.expect(page.locator('.party-chip').nth(1)).to_contain_text('on Cellar')
    pw.expect(page.locator('.party-chip').first.locator('.party-map')).to_have_text('')
    page.locator('#party-settings summary').click()
    pw.expect(page.locator('#party-players .party-player')).to_have_count(2)
    pw.expect(page.locator('.party-scribe-box[value="7"]')).to_be_checked()          # alice is a scribe
    assert page.locator('.party-scribe-box[value="8"]').is_disabled()             # bob is no member yet
    page.locator('.party-member[value="8"]').check()
    page.locator('.party-scribe-box[value="8"]').check()
    page.locator('.party-scribe-box[value="7"]').uncheck()
    page.click('#party-members-save')
    page.wait_for_function("document.querySelector('#toast').textContent.includes('Players saved')")
    assert state['posts'][-1] == ('/api/maps/1/parties/1/members', {'user_ids': [7, 8], 'scribe_ids': [8]})
    page.check('#party-shared-blank')
    page.wait_for_function("document.querySelector('#toast').textContent.includes('only the background')")
    assert state['posts'][-1] == ('/api/maps/1/parties/shared', {'blank': True})
    # Choosing party 2 takes the DM to its map.
    page.route('**/maps/5', lambda r: r.fulfill(content_type='text/html', body='<title>Cellar</title>'))
    parties['active'] = 2
    page.locator('#viewport').focus()
    press_until(page, '2', "location.pathname === '/maps/5'")
    assert not state['errors']


def test_join_takes_the_dm_to_the_remaining_partys_map(page):
    import copy
    state = editor(page)
    open_fog(page)
    parties = copy.deepcopy(PARTIES)
    parties['active'] = 2
    parties['list'][0].update(map_id=5, map_name='Maze 1')     # party 1 elsewhere; the DM is on party 2's map
    state['data']['parties'] = parties
    state['data']['fog_version'] += 1
    page.click('#retry-map-load')
    pw.expect(page.locator('.party-chip')).to_have_count(2)
    page.route('**/maps/5', lambda r: r.fulfill(content_type='text/html', body='<title>Maze 1</title>'))
    page.evaluate("window.confirm = () => true")
    parties['active'] = 1                                         # what the server answers after the join
    parties['list'] = parties['list'][:1]
    page.click('#party-merge')
    page.wait_for_url('**/maps/5')
    assert ('/api/maps/1/parties/merge', {'party': 2, 'into': 1}) in state['posts']
