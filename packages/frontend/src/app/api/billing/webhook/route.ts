import { NextRequest, NextResponse } from 'next/server';
import Stripe from 'stripe';
import { headers } from 'next/headers';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2024-06-20',
});

const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET!;

export async function POST(request: NextRequest) {
  try {
    const body = await request.text();
    const headersList = headers();
    const signature = headersList.get('stripe-signature');

    if (!signature) {
      return NextResponse.json(
        { error: 'Missing stripe-signature header' },
        { status: 400 }
      );
    }

    let event: Stripe.Event;

    try {
      event = stripe.webhooks.constructEvent(body, signature, webhookSecret);
    } catch (err) {
      console.error('Webhook signature verification failed:', err);
      return NextResponse.json(
        { error: 'Invalid signature' },
        { status: 400 }
      );
    }

    // Handle the event
    switch (event.type) {
      case 'customer.subscription.created':
        await handleSubscriptionCreated(event.data.object as Stripe.Subscription);
        break;

      case 'customer.subscription.updated':
        await handleSubscriptionUpdated(event.data.object as Stripe.Subscription);
        break;

      case 'customer.subscription.deleted':
        await handleSubscriptionDeleted(event.data.object as Stripe.Subscription);
        break;

      case 'invoice.payment_succeeded':
        await handlePaymentSucceeded(event.data.object as Stripe.Invoice);
        break;

      case 'invoice.payment_failed':
        await handlePaymentFailed(event.data.object as Stripe.Invoice);
        break;

      case 'customer.subscription.trial_will_end':
        await handleTrialWillEnd(event.data.object as Stripe.Subscription);
        break;

      default:
        console.log(`Unhandled event type: ${event.type}`);
    }

    return NextResponse.json({ received: true });
  } catch (error) {
    console.error('Webhook error:', error);
    return NextResponse.json(
      { error: 'Webhook handler failed' },
      { status: 500 }
    );
  }
}

async function handleSubscriptionCreated(subscription: Stripe.Subscription) {
  console.log('Subscription created:', subscription.id);
  
  // Update user subscription status in your database
  const userId = subscription.metadata.userId;
  const planId = subscription.metadata.planId;
  const billingCycle = subscription.metadata.billingCycle;
  
  // TODO: Update user record in database
  // await updateUserSubscription(userId, {
  //   stripeSubscriptionId: subscription.id,
  //   planId,
  //   billingCycle,
  //   status: subscription.status,
  //   currentPeriodStart: new Date(subscription.current_period_start * 1000),
  //   currentPeriodEnd: new Date(subscription.current_period_end * 1000),
  // });
}

async function handleSubscriptionUpdated(subscription: Stripe.Subscription) {
  console.log('Subscription updated:', subscription.id);
  
  const userId = subscription.metadata.userId;
  
  // TODO: Update user subscription in database
  // await updateUserSubscription(userId, {
  //   status: subscription.status,
  //   currentPeriodStart: new Date(subscription.current_period_start * 1000),
  //   currentPeriodEnd: new Date(subscription.current_period_end * 1000),
  // });
}

async function handleSubscriptionDeleted(subscription: Stripe.Subscription) {
  console.log('Subscription deleted:', subscription.id);
  
  const userId = subscription.metadata.userId;
  
  // TODO: Update user subscription status to cancelled
  // await updateUserSubscription(userId, {
  //   status: 'cancelled',
  //   cancelledAt: new Date(),
  // });
}

async function handlePaymentSucceeded(invoice: Stripe.Invoice) {
  console.log('Payment succeeded for invoice:', invoice.id);
  
  if (invoice.subscription) {
    // TODO: Record successful payment in database
    // await recordPayment({
    //   invoiceId: invoice.id,
    //   subscriptionId: invoice.subscription as string,
    //   amount: invoice.amount_paid,
    //   currency: invoice.currency,
    //   status: 'paid',
    //   paidAt: new Date(invoice.status_transitions.paid_at! * 1000),
    // });
  }
}

async function handlePaymentFailed(invoice: Stripe.Invoice) {
  console.log('Payment failed for invoice:', invoice.id);
  
  if (invoice.subscription) {
    // TODO: Handle failed payment
    // - Send notification to user
    // - Update subscription status if needed
    // - Implement retry logic
    
    // await recordPayment({
    //   invoiceId: invoice.id,
    //   subscriptionId: invoice.subscription as string,
    //   amount: invoice.amount_due,
    //   currency: invoice.currency,
    //   status: 'failed',
    //   failedAt: new Date(),
    // });
    
    // Send notification email
    // await sendPaymentFailedNotification(invoice);
  }
}

async function handleTrialWillEnd(subscription: Stripe.Subscription) {
  console.log('Trial will end for subscription:', subscription.id);
  
  const userId = subscription.metadata.userId;
  
  // TODO: Send trial ending notification
  // await sendTrialEndingNotification(userId, subscription);
}