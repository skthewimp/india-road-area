"""Export the local interactive map as a high-resolution PNG using Chrome."""
from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path(__file__).resolve().parent
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 800, 'height': 1040}, device_scale_factor=3)
    page.goto((folder / 'road-area.html').as_uri())
    page.add_style_tag(content="""
        body {background:white;padding:24px 35px 0;color:#26221f}
        header {padding-top:11px;border-color:#005344}
        h1 {font: bold 36px/1.15 Georgia;letter-spacing:-.8px;margin:0 0 5px}
        p {font-size:17px;margin:0;color:#514b47}
        main {display:block;margin:8px 0 0}
        #plot {height:797px}
        #controls, section + section {display:none}
        #legend {font-size:15px;gap:35px;margin:6px 0 34px;align-items:center}
        #ramp {position:relative;width:570px;height:16px;box-shadow:inset 0 0 0 1px #0002}
        #ramp span {position:absolute;top:22px;transform:translateX(-50%);white-space:nowrap}
        #ramp span::before {content:"";position:absolute;top:-7px;left:50%;height:5px;border-left:1px solid}
        #ramp .mid {font-weight:700}
        #legend i {height:16px;width:18px;border-radius:2px}
        footer {font-size:14px;padding-top:9px;line-height:1.5}
    """)
    page.evaluate("""() => {
        const values = rows.map(d=>d.row.road_share).filter(x=>x!=null).sort((a,b)=>a-b);
        const median = values[Math.floor(values.length/2)] * 100;
        const max = values.at(-1) * 100;
        // Spread out the low shares while keeping the full urban tail visible.
        const position = pct => Math.log1p(pct) / Math.log1p(max);
        const stops = [
            [0,'#d53858'], [.8,'#fa8a59'], [median,'#ffe482'],
            [2.5,'#69bd80'], [4,'#16876e'], [8,'#005c50'], [max,'#002e34']
        ];
        // Sample the same continuous gradient for the polygon fills and key.
        const strip = document.createElement('canvas');
        strip.width = 4096;
        strip.height = 1;
        const brush = strip.getContext('2d');
        const gradient = brush.createLinearGradient(0,0,strip.width,0);
        for (const [pct,colour] of stops) gradient.addColorStop(position(pct),colour);
        brush.fillStyle = gradient;
        brush.fillRect(0,0,strip.width,1);
        const rgb = brush.getImageData(0,0,strip.width,1).data;
        for (const d of regions) {
            const x = d.row?.road_share;
            if (x == null) {
                d.colour = '#b8bdc7';
                continue;
            }
            const i = 4 * Math.round(position(100*x) * (strip.width-1));
            d.colour = 'rgb('+rgb.slice(i,i+3).join(',')+')';
        }
        $('#legend').innerHTML = '<div id="ramp"></div><span><i style="background:#b8bdc7"></i>No data</span>';
        const ramp = $('#ramp');
        ramp.style.background = 'url('+strip.toDataURL()+') 0 0 / 100% 100%';
        for(const pct of [0,.5,1,median,3,5,10,20,max]){
            const label = document.createElement('span');
            label.style.left = 100*position(pct)+'%';
            label.textContent = fmt(pct,1)+'%';
            if (pct===median) label.className = 'mid';
            ramp.append(label);
        }
        $('header').innerHTML = '<h1>How much of India’s land is road?</h1>'+
          '<p>Estimated road area as a share of total area in '+fmt(values.length)+' subdistricts. Median '+fmt(median,1)+'%.</p>';
        $('footer').innerHTML = 'Road area = detected length × estimated width. Widths start at about 7 m. Junctions can count twice.<br>'+
          'Sources: Microsoft Road Detections (April 2025, ODbL) and India’s Local Government Directory.';
        fit(regions);
    }""")
    page.wait_for_function('document.querySelector("canvas").height === 797 * devicePixelRatio && !frame')
    print(page.locator('footer').bounding_box())
    page.screenshot(path=folder / 'road-area.png', full_page=True)
    browser.close()
