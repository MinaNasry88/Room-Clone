(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (if (and (== (`self.ViewTag`) "Cam.SignsDrawer") (not (and (or (`self.HasGreat`) (`self.PlacedGreat`)) (`self.HasCrank`))))
          (`self.ShowCaption` "Take what the drawer holds: click the crank, and the great wheel." 7.0)
          (elif (`self.MazeDone`)
            (if (== (`self.ViewTag`) "Cam.Back")
              (if (`self.TrainWhole`)
                (`self.ShowCaption` "The train is whole, and too stiff for a finger. The first wheel ends in a square boss: the crank is made for it." 9.0)
                (elif (!= (`self.InHand`) "None")
                  (`self.ShowCaption` "Offer the wheel to a bare spindle: click the spindle. Each wheel fits one place only." 8.0)
                  (elif (or (`self.HasWheel`) (`self.HasGreat`))
                    (`self.ShowCaption` "Two spindles stand bare. Click a wheel in your inventory to take it in hand, then click the spindle it belongs on." 9.0)
                    (else
                      (`self.ShowCaption` "A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials: press 9." 9.0)))))
              (else
                (`self.ShowCaption` "Two doors have sprung open on the back of the casket: press 0." 7.0)))
            (elif (== (`self.ViewTag`) "Cam.Maze")
              (`self.ShowCaption` "Drag across the glass to tip the tray. Every ring has a gap: walk the ball inward, ring by ring, to the hole at the centre." 9.0)
              (else
                (`self.ShowCaption` "The lid holds a steel ball in a ring maze. Lean over it: click the glass, or press M." 8.0)))))
        (else
          (`self.ShowCaption` "The drawer under the three dials is free. Draw it out: a crank and a great wheel lie inside." 8.0)))
      (elif (`self.DoorOpen`)
        (if (and (`self.HasGlass`) (or (`self.HasWheel`) (`self.PlacedSmall`)))
          (if (`self.SignsSeen`)
            (if (== (`self.ViewTag`) "Cam.Signs")
              (`self.ShowCaption` "Set the dials left to right: comet, crescent moon, ringed world, each under its pointer." 8.0)
              (else
                (`self.ShowCaption` "A comet, a moon, a ringed world, in that order. The left face of the casket has three dials: press 8." 9.0)))
            (elif (`self.GlassOn`)
              (`self.ShowCaption` "Carry the glass over the letter. Press 7 to lean in, and look where the page is bare." 8.0)
              (else
                (`self.ShowCaption` "The letter promised more, for the glass alone. Raise the glass (click it, or press L) and read the letter again: press 7." 9.0))))
          (else
            (`self.ShowCaption` "The little cupboard stands open. Take what it holds." 7.0)))
        (elif (`self.KeyInLock`)
          (`self.ShowCaption` "The key stands in the lock. Turn it by hand, a quarter turn clockwise." 7.0)
          (elif (`self.HasKey`)
            (if (== (`self.ViewTag`) "Cam.Lock")
              (`self.ShowCaption` "A small brass tear hangs over the keyhole. Swing it all the way aside, then click the keyhole." 8.0)
              (else
                (`self.ShowCaption` "A key wants a lock. Try another face of the casket: press 6 for the right-hand side." 7.0)))
            (elif (`self.HasMedallion`)
              (if (`self.Inspecting`)
                (`self.ShowCaption` "Its upper leaf turns against the lower. Drag it a quarter turn, clockwise." 7.0)
                (else
                  (`self.ShowCaption` "The medallion deserves a closer look. Click it in your inventory." 6.0)))
              (elif (`self.Solved`)
                (`self.ShowCaption` "The drawer under the front face is loose. Draw it out and take what lies inside." 7.0)
                (else
                  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 8.0))))))))))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _returnvalue (* (+ (+ 0.3 (* 0.7 (`self.SlotAlpha`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.SlotAlpha`) 3.14159)))) (+ 1.0 (* 0.1 (`self.SlotHotA`)))))
  (if (`KismetSystemLibrary.IsValid` (`self.CaptionWidget`))
    (set `self.CaptionAlpha` (`KismetMathLibrary.FInterpTo` (`self.CaptionAlpha`) (select `bool` (< (`GameplayStatics.GetTimeSeconds`) (`self.CaptionUntil`)) :`true` 1.0) DeltaSeconds 2.5))
    (`Widget.SetRenderOpacity` (`self.CaptionWidget`) (`self.CaptionAlpha`))
    (set `self.CapLift` (`KismetMathLibrary.FInterpTo` (`self.CapLift`) (select `bool` (`self.Inspecting`) :`true` 96.0) DeltaSeconds 6.0))
    (`Widget.SetRenderTranslation` (`self.CaptionWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (* (`self.CapLift`) -1.0))))
  (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
    (set `self.SlotAlpha` (`KismetMathLibrary.FInterpTo` (`self.SlotAlpha`) (select `bool` (`self.HasMedallion`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.SlotHotA` (`KismetMathLibrary.FInterpTo` (`self.SlotHotA`) (`self.SlotHot`) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.InventoryWidget`) (`self.SlotAlpha`))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.InventoryWidget`)) (`KismetMathLibrary.MakeVector2D` _returnvalue _returnvalue)))
  (bind _over (`self.OverItem` "Glass"))
  (bind _over_2 (`self.OverItem` "Wheel"))
  (bind _over_3 (`self.OverItem` "Great"))
  (bind _over_4 (`self.OverItem` "Crank"))
  (set `self.GlassHot` (select `bool` (and (`self.HasGlass`) _over) :`true` 1.0))
  (set `self.WheelHot` (select `bool` (and (`self.HasWheel`) _over_2) :`true` 1.0))
  (set `self.GreatHot` (select `bool` (and (`self.HasGreat`) _over_3) :`true` 1.0))
  (set `self.CrankHot` (select `bool` (and (`self.HasCrank`) _over_4) :`true` 1.0))
  (if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5) (> (`self.GreatHot`) 0.5) (> (`self.CrankHot`) 0.5))
    (if (not (`self.ItemHover`))
      (set `self.ItemHover` true)
      (set `self.CurrentMouseCursor` "Hand"))
    (elif (`self.ItemHover`)
      (set `self.ItemHover` false)
      (set `self.CurrentMouseCursor` "Default")))
  (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
    (bind _y (`self.SlotOffset` "Glass"))
    (set `self.GlassA` (`KismetMathLibrary.FInterpTo` (`self.GlassA`) (select `bool` (`self.HasGlass`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.GlassY` (`KismetMathLibrary.FInterpTo` (`self.GlassY`) _y DeltaSeconds 7.0))
    (set `self.GlassHotA` (`KismetMathLibrary.FInterpTo` (`self.GlassHotA`) (select `bool` (or (> (`self.GlassHot`) 0.5) (`self.GlassOn`)) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.GlassWidget`) (`self.GlassA`))
    (`Widget.SetRenderTranslation` (`self.GlassWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.GlassY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GlassWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
    (bind _y_2 (`self.SlotOffset` "Wheel"))
    (set `self.WheelA` (`KismetMathLibrary.FInterpTo` (`self.WheelA`) (select `bool` (`self.HasWheel`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.WheelY` (`KismetMathLibrary.FInterpTo` (`self.WheelY`) _y_2 DeltaSeconds 7.0))
    (set `self.WheelHotA` (`KismetMathLibrary.FInterpTo` (`self.WheelHotA`) (select `bool` (or (> (`self.WheelHot`) 0.5) (== (`self.InHand`) "Wheel")) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.WheelWidget`) (`self.WheelA`))
    (`Widget.SetRenderTranslation` (`self.WheelWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.WheelY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.WheelWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.GreatWidget`))
    (bind _y_3 (`self.SlotOffset` "Great"))
    (set `self.GreatA` (`KismetMathLibrary.FInterpTo` (`self.GreatA`) (select `bool` (`self.HasGreat`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.GreatY` (`KismetMathLibrary.FInterpTo` (`self.GreatY`) _y_3 DeltaSeconds 7.0))
    (set `self.GreatHotA` (`KismetMathLibrary.FInterpTo` (`self.GreatHotA`) (select `bool` (or (> (`self.GreatHot`) 0.5) (== (`self.InHand`) "Great")) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.GreatWidget`) (`self.GreatA`))
    (`Widget.SetRenderTranslation` (`self.GreatWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.GreatY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GreatWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.GreatA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GreatA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GreatHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.GreatA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GreatA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GreatHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.CrankWidget`))
    (bind _y_4 (`self.SlotOffset` "Crank"))
    (set `self.CrankA` (`KismetMathLibrary.FInterpTo` (`self.CrankA`) (select `bool` (`self.HasCrank`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.CrankY` (`KismetMathLibrary.FInterpTo` (`self.CrankY`) _y_4 DeltaSeconds 7.0))
    (set `self.CrankHotA` (`KismetMathLibrary.FInterpTo` (`self.CrankHotA`) (select `bool` (> (`self.CrankHot`) 0.5) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.CrankWidget`) (`self.CrankA`))
    (`Widget.SetRenderTranslation` (`self.CrankWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.CrankY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.CrankWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.CrankA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.CrankA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.CrankHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.CrankA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.CrankA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.CrankHotA`))))))))

(event `ItemLifted`
  (params (Line :type Text) (View :type Name) (Id :type Name))
  (set `self.Lifting` true)
  (if (== Id "Glass")
    (set `self.GlassRes` true))
  (if (== Id "Wheel")
    (set `self.WheelRes` true))
  (if (== Id "Great")
    (set `self.GreatRes` true))
  (if (== Id "Crank")
    (set `self.CrankRes` true))
  (`self.ShowCaption` Line 6.5)
  (`self.GoToView` View 0.8))

(event `ItemTaken`
  (params (Id :type Name))
  (set `self.Lifting` false)
  (if (== Id "Glass")
    (set `self.HasGlass` true)
    (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
      (`Widget.SetVisibility` (`self.GlassWidget`) "SelfHitTestInvisible"))
    (elif (== Id "Wheel")
      (set `self.HasWheel` true)
      (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
        (`Widget.SetVisibility` (`self.WheelWidget`) "SelfHitTestInvisible"))
      (elif (== Id "Great")
        (set `self.HasGreat` true)
        (if (`KismetSystemLibrary.IsValid` (`self.GreatWidget`))
          (`Widget.SetVisibility` (`self.GreatWidget`) "SelfHitTestInvisible"))
        (elif (== Id "Crank")
          (set `self.HasCrank` true)
          (if (`KismetSystemLibrary.IsValid` (`self.CrankWidget`))
            (`Widget.SetVisibility` (`self.CrankWidget`) "SelfHitTestInvisible"))
          (else
            (set `self.HasMedallion` true)
            (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
              (`Widget.SetVisibility` (`self.InventoryWidget`) "SelfHitTestInvisible"))))))))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.Inspecting`)
      _
      (elif (> (`self.GlassHot`) 0.5)
        (`self.ToggleGlass`)
        (elif (> (`self.WheelHot`) 0.5)
          (`self.TakeInHand` "Wheel")
          (elif (> (`self.GreatHot`) 0.5)
            (`self.TakeInHand` "Great")
            (elif (> (`self.CrankHot`) 0.5)
              (if (`self.TrainWhole`)
                (`self.ShowCaption` "The square socket is worn bright with use. The first wheel of the train ends in a square to match." 8.0)
                (else
                  (`self.ShowCaption` "The square socket is worn bright with use. Someone wound this often." 7.0))))))))))

(event `self.ReceiveBeginPlay`
  (set `self.bShowMouseCursor` true)
  (bind _returnvalue (`|CreateWidget` "/Game/Vesper/UI/WBP_Caption.WBP_Caption_C" self))
  (set `self.CaptionWidget` _returnvalue)
  (`UserWidget.AddToViewport` _returnvalue 0)
  (`Widget.SetRenderOpacity` _returnvalue 0.0)
  (bind _returnvalue_2 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.InventoryWidget` _returnvalue_2)
  (`UserWidget.AddToViewport` _returnvalue_2 1)
  (`Widget.SetRenderOpacity` _returnvalue_2 0.0)
  (`Widget.SetVisibility` _returnvalue_2 "Collapsed")
  (bind _returnvalue_3 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.GlassWidget` _returnvalue_3)
  (`UserWidget.AddToViewport` _returnvalue_3 1)
  (`Widget.SetRenderOpacity` _returnvalue_3 0.0)
  (`Widget.SetVisibility` _returnvalue_3 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_3) (`self.GlassIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_3) "VESPER GLASS")
  (bind _returnvalue_4 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.WheelWidget` _returnvalue_4)
  (`UserWidget.AddToViewport` _returnvalue_4 1)
  (`Widget.SetRenderOpacity` _returnvalue_4 0.0)
  (`Widget.SetVisibility` _returnvalue_4 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_4) (`self.WheelIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_4) "SMALL WHEEL")
  (bind _returnvalue_5 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.GreatWidget` _returnvalue_5)
  (`UserWidget.AddToViewport` _returnvalue_5 1)
  (`Widget.SetRenderOpacity` _returnvalue_5 0.0)
  (`Widget.SetVisibility` _returnvalue_5 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_5) (`self.GreatIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_5) "GREAT WHEEL")
  (bind _returnvalue_6 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.CrankWidget` _returnvalue_6)
  (`UserWidget.AddToViewport` _returnvalue_6 1)
  (`Widget.SetRenderOpacity` _returnvalue_6 0.0)
  (`Widget.SetVisibility` _returnvalue_6 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_6) (`self.CrankIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_6) "WINDING CRANK")
  (`self.GoToView` "Cam.Hero")
  (`KismetSystemLibrary.Delay` 1.5)
  (`self.GoToView` "Cam.Dial" 2.5)
  (`KismetSystemLibrary.Delay` 2.2)
  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 10.0))

(event `GoToView`
  (params (Tag :type Name) (Blend :type "Float (single-precision)"))
  (if (not (`self.Inspecting`))
    (set `self.ViewTag` Tag)
    (if (!= Tag "Cam.Back")
      (set `self.InHand` "None"))
    (bind _outactors (`GameplayStatics.GetAllActorsWithTag` Tag))
    (for _array_element _outactors
      (`self.SetViewTargetWithBlend` _array_element Blend "VTBlend_EaseInOut" 2.0))))

(event `ToggleGlass`
  (if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)))
    (set `self.GlassOn` (not (`self.GlassOn`)))
    (if (`self.GlassOn`)
      (set `self.InHand` "None"))
    (`GameplayStatics.PlaySound2D` (`self.GlassSound`))
    (if (and (`self.GlassOn`) (not (`self.GlassUsed`)))
      (set `self.GlassUsed` true)
      (`self.ShowCaption` "The glass follows your hand. Look at old things through it." 6.0))))

(event `TakeInHand`
  (params (Id :type Name))
  (if (not (or (and (== Id "Wheel") (`self.HasWheel`)) (and (== Id "Great") (`self.HasGreat`))))
    _
    (elif (and (== (`self.ViewTag`) "Cam.Back") (`self.BackOpen`) (not (`self.Lifting`)))
      (if (== (`self.InHand`) Id)
        (set `self.InHand` "None")
        (else
          (set `self.InHand` Id)
          (set `self.GlassOn` false)
          (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.45 1.3)
          (if (not (`self.HandSaid`))
            (set `self.HandSaid` true)
            (`self.ShowCaption` "The wheel is in your hand. Offer it to a spindle." 6.0))))
      (elif (== Id "Wheel")
        (`self.ShowCaption` "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other." 7.0)
        (else
          (`self.ShowCaption` "Twenty-four teeth in red bronze. Heavy for its size." 7.0))))))

(event `WheelSeated`
  (params (Id :type Name))
  (set `self.InHand` "None")
  (if (== Id "Wheel")
    (set `self.HasWheel` false)
    (set `self.WheelRes` false)
    (set `self.PlacedSmall` true)
    (else
      (set `self.HasGreat` false)
      (set `self.GreatRes` false)
      (set `self.PlacedGreat` true)))
  (if (and (`self.PlacedSmall`) (`self.PlacedGreat`))
    (`KismetSystemLibrary.Delay` 0.9)
    (set `self.TrainWhole` true)
    (`self.ShowCaption` "The train is whole. It wants only a hand to drive it." 8.0)
    (elif (== Id "Wheel")
      (`self.ShowCaption` "The small wheel drops home, and its teeth find their neighbours." 6.0)
      (else
        (`self.ShowCaption` "The great wheel drops home, and its teeth find their neighbours." 6.0)))))

(event `TrainStiff`
  (if (> (- (`GameplayStatics.GetTimeSeconds`) (`self.StiffAt`)) 9.0)
    (set `self.StiffAt` (`GameplayStatics.GetTimeSeconds`))
    (`self.ShowCaption` "The whole train stirs, and stops. There is weight on it now: more than a finger can shift." 8.0)))

(event `MazeSolved`
  (set `self.MazeDone` true)
  (`self.ShowCaption` "The ball drops, and rolls on, somewhere inside the walls." 4.5)
  (`self.GoToView` "Cam.Back" 2.0))

(event `BackOpened`
  (set `self.BackOpen` true)
  (`self.ShowCaption` "It struck something. On the far side, two doors spring apart." 8.0))

(event `Key|M`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Maze" 1.4)))

(event `Key|Zero`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Back" 1.4)))

(event `SignsSolved`
  (set `self.PinsDown` true)
  (`self.ShowCaption` "Three pins fall, one after another." 7.0)
  (`KismetSystemLibrary.Delay` 1.1)
  (`self.GoToView` "Cam.SignsDrawer" 2.0))

(event `SignsDrawerOpened`
  (set `self.SignsDrawerSeen` true)
  (`self.ShowCaption` "A crank handle, and a great wheel of twenty-four teeth. Their places are elsewhere on the casket." 8.0))

(event `Key|Eight`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Signs" 1.4)))

(event `Key|Nine`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.SignsDrawer" 1.4)))

(event `Key|L`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.ToggleGlass`)))

(event `Key|Seven`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Letter" 1.4)))

(event `KeyUsed`
  (set `self.HasKey` false)
  (set `self.HasMedallion` false)
  (set `self.KeyInLock` true))

(event `LockOpened`
  (set `self.DoorOpen` true)
  (`self.ShowCaption` "The bolt draws back, and the door lets go of its frame." 7.0))

(event `Key|Six`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Lock" 1.4)))

(event `KeyRevealed`
  (set `self.HasKey` true)
  (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
    (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` (`self.InventoryWidget`)) (`self.KeyIcon`) false)
    (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` (`self.InventoryWidget`)) "FOLDING KEY")))

(event `PuzzleSolved`
  (set `self.Solved` true)
  (`self.ShowCaption` "Somewhere beneath the star, a catch lets go." 7.0)
  (`KismetSystemLibrary.Delay` 0.9)
  (`self.GoToView` "Cam.Drawer" 2.0))

(event `Key|Five`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Drawer" 1.4)))

(event `ShowCaption`
  (params (Line :type Text) (Seconds :type "Float (double-precision)"))
  (if (`KismetSystemLibrary.IsValid` (`self.CaptionWidget`))
    (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Caption.CaptionText` (`self.CaptionWidget`)) Line)
    (set `self.CaptionUntil` (+ (`GameplayStatics.GetTimeSeconds`) Seconds))))

(event `Key|Four`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Close" 1.4)))

(event `Key|One`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Hero" 1.4)))

(event `Key|Two`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Dial" 1.4)))

(event `Key|Three`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Top" 1.4)))

(event `Key|MouseScrollUp`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Dial" 1.4)))

(event `Key|MouseScrollDown`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Hero" 1.4)))

(fn `OverItem`
  (params (Id :type Name))
  (returns (Over :type Boolean))
  (bind (_locationx _locationy _returnvalue) (`self.GetMousePosition`))
  (bind _returnvalue_2 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GlassWidget`))))
  (bind (_x _y) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_2 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_2 _y_2) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_2 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_2))))
  (bind _returnvalue_3 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.WheelWidget`))))
  (bind (_x_3 _y_3) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_3 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_4 _y_4) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_3 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_3))))
  (bind _returnvalue_4 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GreatWidget`))))
  (bind (_x_5 _y_5) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_4 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_6 _y_6) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_4 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_4))))
  (bind _returnvalue_5 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.CrankWidget`))))
  (bind (_x_7 _y_7) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_5 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_8 _y_8) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_5 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_5))))
  (if (and (== (`local.Id`) "Glass") (`KismetSystemLibrary.IsValid` (`self.GlassWidget`)))
    (return (and _returnvalue (>= _locationx _x) (<= _locationx _x_2) (>= _locationy _y) (<= _locationy _y_2)))
    (elif (and (== (`local.Id`) "Wheel") (`KismetSystemLibrary.IsValid` (`self.WheelWidget`)))
      (return (and _returnvalue (>= _locationx _x_3) (<= _locationx _x_4) (>= _locationy _y_3) (<= _locationy _y_4)))
      (elif (and (== (`local.Id`) "Great") (`KismetSystemLibrary.IsValid` (`self.GreatWidget`)))
        (return (and _returnvalue (>= _locationx _x_5) (<= _locationx _x_6) (>= _locationy _y_5) (<= _locationy _y_6)))
        (elif (and (== (`local.Id`) "Crank") (`KismetSystemLibrary.IsValid` (`self.CrankWidget`)))
          (return (and _returnvalue (>= _locationx _x_7) (<= _locationx _x_8) (>= _locationy _y_7) (<= _locationy _y_8)))
          (else
            (return false)))))))

(fn `SlotOffset`
  (params (Id :type Name))
  (returns (Y :type "Float (double-precision)"))
  (locals (N :type "Float (double-precision)") (I :type "Float (double-precision)"))
  (set `local.N` (+ (+ (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)) (select `bool` (`self.GreatRes`) :`true` 1.0)) (select `bool` (`self.CrankRes`) :`true` 1.0)))
  (if (== (`local.Id`) "Glass")
    (set `local.I` 0.0)
    (elif (== (`local.Id`) "Wheel")
      (set `local.I` (select `bool` (`self.GlassRes`) :`true` 1.0))
      (elif (== (`local.Id`) "Great")
        (set `local.I` (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)))
        (elif (== (`local.Id`) "Crank")
          (set `local.I` (+ (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)) (select `bool` (`self.GreatRes`) :`true` 1.0)))
          (else
            (set `local.I` (* (- (`local.N`) 1.0) 0.5)))))))
  (return (* (- (`local.I`) (* (- (`local.N`) 1.0) 0.5)) 108.0)))

(fn `UserConstructionScript`)
