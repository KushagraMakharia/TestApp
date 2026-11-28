export function shippingMessage(cart) {
  if (!cart.lines.length) return '';
  const remaining = Math.max(0, 75 - Number(cart.subtotal));
  return remaining === 0
    ? 'Your bag qualifies for free delivery.'
    : `You are $${remaining.toFixed(2)} away from free delivery.`;
}
