Driver for the EPD display

Render a state into an image and display it on an EPD display.

The state may be obtained by running a command that outputs a JSON object, or by using HTTP PUT method on `/state` endpoint.

For a demo:

```bash
astro-epd-display -scrape-command mobindi/scrape.sh --template mobindi/template.yaml
```

The Mobindi scraper polls `/sys/class/power_supply` every two seconds. It shows
the first battery with a valid capacity (in name order), using four charge
segments; a lightning bolt indicates that an external power supply reports
itself online. If no battery is available, the battery indicator is hidden.
