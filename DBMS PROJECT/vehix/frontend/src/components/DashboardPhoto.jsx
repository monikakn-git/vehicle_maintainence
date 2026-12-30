import React from 'react';

const dashboardPhotos = {
  schedule: {
    src: 'https://images.unsplash.com/photo-1730453075684-2ad6232ab451?auto=format&fit=crop&w=1600&q=82',
    alt: 'A car prepared for routine service in a professional maintenance bay',
    credit: 'Maxx Sas',
    href: 'https://unsplash.com/photos/a-service-bay-with-a-car-in-the-garage-Wi0UCLsvShA',
  },
  workOrders: {
    src: 'https://images.unsplash.com/photo-1640291167497-d9e994ad2b52?auto=format&fit=crop&w=1600&q=82',
    alt: 'A technician working on a vehicle in a garage',
    credit: 'Rafael Hoyos Weht',
    href: 'https://unsplash.com/photos/a-man-working-on-a-car-in-a-garage-73rRn7k37Lg',
  },
  maintenanceAI: {
    src: 'https://images.unsplash.com/photo-1643306966929-5a03336903d7?auto=format&fit=crop&w=1600&q=82',
    alt: 'A vehicle dashboard with an attached digital diagnostic device',
    credit: 'Olena Bohovyk',
    href: 'https://unsplash.com/photos/the-dashboard-of-a-car-with-a-digital-device-attached-to-it-JwELj7Av6m8',
  },
  operations: {
    src: 'https://images.unsplash.com/photo-1766561994067-dbd575e1cff2?auto=format&fit=crop&w=1600&q=82',
    alt: 'Commercial trucks traveling on a highway for fleet operations',
    credit: 'Juan Pablo',
    href: 'https://unsplash.com/photos/two-trucks-on-a-highway-under-cloudy-sky-BFypIgR6FH8',
  },
};

export default function DashboardPhoto({ dashboard, variant = 'header' }) {
  const photo = dashboardPhotos[dashboard];
  if (!photo) return null;

  return (
    <>
      <img
        className={variant === 'panel' ? 'dashboard-panel-photo' : 'dashboard-photo'}
        src={photo.src}
        alt={variant === 'panel' ? '' : photo.alt}
        aria-hidden={variant === 'panel' ? 'true' : undefined}
        fetchPriority={variant === 'panel' ? 'low' : 'high'}
      />
      <a
        className={variant === 'panel' ? 'dashboard-panel-photo-credit' : 'dashboard-photo-credit'}
        href={photo.href}
        target="_blank"
        rel="noreferrer"
        aria-label={`Photo by ${photo.credit}, opens Unsplash in a new tab`}
      >
        Photo by {photo.credit} / Unsplash
      </a>
    </>
  );
}
