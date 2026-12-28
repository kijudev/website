# List available commands
default:
    @just --list

# Generate responsive AVIF/WebP variants from images/ into public/img/
optimize *args:
    python3 scripts/images.py optimize {{ args }}

# Print <picture> markup for an optimized image
snippet name alt="" sizes="100vw":
    python3 scripts/images.py snippet "{{ name }}" --alt "{{ alt }}" --sizes "{{ sizes }}"

# Serve the site locally
dev:
    npx wrangler dev

# Optimize images and deploy to Cloudflare
deploy: optimize
    npx wrangler deploy
