/**
 * Integration example only. This file is NOT a full React Native project build.
 * The main FYP team can paste this screen into their React Native app.
 *
 * Dependencies (in the Android app project): react, react-native.
 * No TypeScript, no embedded model weights. The Python service does all forecasts.
 */
import React from 'react';
import { SafeAreaView } from 'react-native';
import LayyahWheatApp from './Components/LayyahWheatApp';

export default function App() {
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: '#f8fafc' }}>
      <LayyahWheatApp />
    </SafeAreaView>
  );
}
