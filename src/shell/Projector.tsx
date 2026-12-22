import { useRef, useState } from 'react'
import { Image, Pressable, View, Text, StyleSheet } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import Ionicons from '@expo/vector-icons/Ionicons'
import { art } from '../art'
import { useCue } from '../sound'
import { Button, c, s, touch } from './common'

export function Focus({ done }: { done: () => void }) {
  const [f, set] = useState(2)
  const [hint, help] = useState(false)
  const cue = useCue()
  const delta = Math.abs(9 - f)
  const adjust = (x: number) => {
    cue('tap')
    set(Math.max(0, Math.min(12, x)))
  }
  return (
    <View style={{ gap: 14 }}>
      <View
        style={{
          width: '100%',
          aspectRatio: 2,
          borderRadius: 14,
          overflow: 'hidden',
          backgroundColor: 'black',
        }}
      >
        <Image source={art.sky} style={{ width: '100%', height: '100%' }} />
        {delta > 0 && (
          <Image
            source={art.sky}
            style={[
              StyleSheet.absoluteFill,
              { width: '100%', height: '100%', opacity: Math.min(1, 0.58 + 0.14 * delta) },
            ]}
            blurRadius={Math.min(21, delta * 3)}
          />
        )}
        <LinearGradient
          colors={['transparent', '#080913CC']}
          style={[StyleSheet.absoluteFill, { justifyContent: 'flex-end', padding: 10 }]}
        >
          <Text style={{ color: c.paper, fontWeight: '600' }} accessibilityLiveRegion="polite">
            {!delta
              ? 'In focus'
              : delta === 1
                ? 'Almost sharp'
                : delta < 4
                  ? 'Getting clearer'
                  : 'Out of focus'}
          </Text>
        </LinearGradient>
      </View>
      <Text style={s.detail}>Adjust the focus until the lights become sharp points.</Text>
      <View style={[s.row, { gap: 5 }]}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Focus left"
          onPress={() => adjust(f - 1)}
          style={(p) => [s.round, touch(p)]}
        >
          <Ionicons name="remove" color={c.paper} size={19} />
        </Pressable>
        <View style={{ flexDirection: 'row', flex: 1, alignItems: 'center' }}>
          {Array.from({ length: 13 }, (_, i) => (
            <Pressable
              key={i}
              onPress={() => adjust(i)}
              accessibilityRole="button"
              accessibilityLabel={'Focus position ' + i}
              accessibilityState={{ selected: f === i }}
              style={[s.flex, s.center, { height: 50 }]}
            >
              <View
                style={{
                  height: f === i ? 40 : i % 3 === 0 ? 25 : 15,
                  width: i === f ? 4 : 2,
                  borderRadius: 2,
                  backgroundColor: f === i ? c.accent : '#A4929C',
                }}
              />
            </Pressable>
          ))}
        </View>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Focus right"
          onPress={() => adjust(f + 1)}
          style={(p) => [s.round, touch(p)]}
        >
          <Ionicons name="add" color={c.paper} size={19} />
        </Pressable>
      </View>
      {delta === 0 ? (
        <Button
          label="Restore film"
          icon="film-outline"
          onPress={() => {
            cue('projector')
            done()
          }}
        />
      ) : (
        <Button
          outline
          label={hint ? 'Set focus for me' : 'Help me focus'}
          onPress={() => {
            if (hint) adjust(9)
            else help(true)
          }}
        />
      )}
      {hint && delta > 0 && <Text style={s.detail}>Tap the fourth tall mark, counting from the left.</Text>}
    </View>
  )
}
