Driver for the EPD display

Render a state into an image and display it on an EPD display.

The state may be obtained by running a command that outputs a JSON object, or by using HTTP PUT method on `/state` endpoint.

For a demo:

```bash
astro-epd-display -scrape-command mobindi/scrape.sh --template mobindi/template.yaml
```

The Mobindi scraper polls `/sys/class/power_supply` every two seconds. The
battery indicator shows a lightning bolt when external power is online; otherwise
it shows the first valid capacity (in name order) using four charge segments.
When capacity is unavailable, the battery is empty. If neither capacity nor
online status is available, the indicator is hidden.
