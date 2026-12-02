# The Craving Edit

A responsive Zomato-inspired React and Vite food discovery demo using React Router for client-side navigation and Tailwind utilities for styling. Run `npm install` and `npm run dev` for local development, `npm run build` for production, and `npm run lint` for static checks.

Use Node 22.15+ for built-in SQLite. Visitors without a session are redirected from Discover (`/`) and Food (`/food`) to signup. Register with a name, email, 10-digit phone and matching passwords, then log in with email or phone. The carousel links to menu collections; the Food page combines dietary, collection and text filters.

The local account API runs alongside `npm run dev` and `npm run preview`. Accounts and one-day sessions persist in SQLite under `.zomatoapp` in the server user's home directory (override with `ZOMATO_ACCOUNT_DIR`). Passwords are salted and hashed with scrypt; session tokens are sent in HttpOnly cookies. Email and phone are checked for format, not ownership.

The UI adapts these free PrebuiltUI components for the food discovery app: [Navbar Light with Shadow](https://prebuiltui.com/components/navbar#navbar-light-with-shadow-af1a), [Footer with Logo & Links](https://prebuiltui.com/components/footer#footer-with-logo--links-7f5d), [Minimalist Image Carousel](https://prebuiltui.com/components/carousel-sections#minimalist-image-carousel-with-navigation-6d82), [Simple Card](https://prebuiltui.com/components/card#simple-card-39a6), [Simple Login Form](https://prebuiltui.com/components/login-form#simple-login-form-af55), and [Modern Sign-Up Form](https://prebuiltui.com/components/login-form#modern-sign-up-form-61be). See the [PrebuiltUI license](https://prebuiltui.com/policies/template-license).

The menu is sample data. The [pizza](https://images.unsplash.com/photo-1574071318508-1cdbab80d002), [burger](https://images.unsplash.com/photo-1568901346375-23c9450c58cd), and [noodle](https://images.unsplash.com/photo-1585032226651-759b368d7246) photographs from Unsplash are served locally. Static-only hosting does not run the account API. For public deployment, provide a production HTTPS backend with persistent storage and login rate limiting.
