# Ticketing System Frontend

A React application powered by Vite, providing a fast and interactive user interface for managing driver tickets.

## Quick Start

Follow these steps to get the development server running on your local machine.

### 1. Prerequisites

Ensure you have [Node.js](https://nodejs.org/) (which includes npm) installed.

### 2. Setup and Installation

Navigate to the frontend directory and install the project dependencies:

```bash
npm install
```

### 3. Running the App

Start the Vite development server with Hot Module Replacement (HMR) enabled:

```bash
npm run dev
```

The application will be accessible at: **[http://localhost:5173](http://localhost:5173)**.

## Features and Configuration

### Vite Ecosystem

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) (or [oxc](https://oxc.rs) when used in [rolldown-vite](https://vite.dev/guide/rolldown)) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

### React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

### Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
