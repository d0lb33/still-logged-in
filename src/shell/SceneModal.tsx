import { Modal, type ModalProps } from 'react-native'

// UIKit presents a modal in its own view controller. Let it resize and
// rotate along with the investigation, including during a display change.
export function SceneModal(props: ModalProps) {
  return (
    <Modal
      supportedOrientations={['portrait', 'portrait-upside-down', 'landscape-left', 'landscape-right']}
      {...props}
    />
  )
}
