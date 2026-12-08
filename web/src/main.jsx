import { createRoot } from 'react-dom/client';
import App from './App';
import './styles.css';
import './docs.css';

const rootNode = document.getElementById('root');

if (!rootNode) {
  throw new Error('Root element not found');
}

createRoot(rootNode).render(<App />);
