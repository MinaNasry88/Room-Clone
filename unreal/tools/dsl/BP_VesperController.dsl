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

(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (if (`self.MazeDone`)
          (if (== (`self.ViewTag`) "Cam.Back")
            (`self.ShowCaption` "A train of wheels, and two spindles standing empty. The wheels that fit them are not far away." 8.0)
            (else
              (`self.ShowCaption` "Two doors have sprung open on the back of the casket: press 0." 7.0)))
          (elif (== (`self.ViewTag`) "Cam.Maze")
            (`self.ShowCaption` "Drag across the glass to tip the tray. Every ring has a gap: walk the ball inward, ring by ring, to the hole at the centre." 9.0)
            (else
              (`self.ShowCaption` "The lid holds a steel ball in a ring maze. Lean over it: click the glass, or press M." 8.0))))
        (else
          (`self.ShowCaption` "The drawer under the three dials is free. Draw it out: a crank and a great wheel lie inside." 8.0)))
      (elif (`self.DoorOpen`)
        (if (and (`self.HasGlass`) (`self.HasWheel`))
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

(event `ToggleGlass`
  (if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)))
    (set `self.GlassOn` (not (`self.GlassOn`)))
    (`GameplayStatics.PlaySound2D` (`self.GlassSound`))
    (if (and (`self.GlassOn`) (not (`self.GlassUsed`)))
      (set `self.GlassUsed` true)
      (`self.ShowCaption` "The glass follows your hand. Look at old things through it." 6.0))))

(event `Key|L`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.ToggleGlass`)))

(event `Key|Seven`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Letter" 1.4)))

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
  (set `self.GlassHot` (select `bool` (and (`self.HasGlass`) _over) :`true` 1.0))
  (set `self.WheelHot` (select `bool` (and (`self.HasWheel`) _over_2) :`true` 1.0))
  (if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5))
    (if (not (`self.ItemHover`))
      (set `self.ItemHover` true)
      (set `self.CurrentMouseCursor` "Hand"))
    (elif (`self.ItemHover`)
      (set `self.ItemHover` false)
      (set `self.CurrentMouseCursor` "Default")))
  (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
    (set `self.GlassA` (`KismetMathLibrary.FInterpTo` (`self.GlassA`) (select `bool` (`self.HasGlass`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.GlassY` (`KismetMathLibrary.FInterpTo` (`self.GlassY`) (select `bool` (and (`self.GlassRes`) (`self.WheelRes`)) :`true` -54.0) DeltaSeconds 7.0))
    (set `self.GlassHotA` (`KismetMathLibrary.FInterpTo` (`self.GlassHotA`) (select `bool` (or (> (`self.GlassHot`) 0.5) (`self.GlassOn`)) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.GlassWidget`) (`self.GlassA`))
    (`Widget.SetRenderTranslation` (`self.GlassWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.GlassY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GlassWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
    (set `self.WheelA` (`KismetMathLibrary.FInterpTo` (`self.WheelA`) (select `bool` (`self.HasWheel`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.WheelY` (`KismetMathLibrary.FInterpTo` (`self.WheelY`) (select `bool` (and (`self.GlassRes`) (`self.WheelRes`)) :`true` 54.0) DeltaSeconds 7.0))
    (set `self.WheelHotA` (`KismetMathLibrary.FInterpTo` (`self.WheelHotA`) (`self.WheelHot`) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.WheelWidget`) (`self.WheelA`))
    (`Widget.SetRenderTranslation` (`self.WheelWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.WheelY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.WheelWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`))))))))

(event `ItemLifted`
  (params (Line :type Text) (View :type Name) (Id :type Name))
  (set `self.Lifting` true)
  (if (== Id "Glass")
    (set `self.GlassRes` true))
  (if (== Id "Wheel")
    (set `self.WheelRes` true))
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
      (else
        (set `self.HasMedallion` true)
        (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
          (`Widget.SetVisibility` (`self.InventoryWidget`) "SelfHitTestInvisible"))))))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.Inspecting`)
      _
      (elif (> (`self.GlassHot`) 0.5)
        (`self.ToggleGlass`)
        (elif (> (`self.WheelHot`) 0.5)
          (`self.ShowCaption` "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other." 7.0))))))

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
  (`self.GoToView` "Cam.Hero")
  (`KismetSystemLibrary.Delay` 1.5)
  (`self.GoToView` "Cam.Dial" 2.5)
  (`KismetSystemLibrary.Delay` 2.2)
  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 10.0))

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

(event `GoToView`
  (params (Tag :type Name) (Blend :type "Float (single-precision)"))
  (if (not (`self.Inspecting`))
    (set `self.ViewTag` Tag)
    (bind _outactors (`GameplayStatics.GetAllActorsWithTag` Tag))
    (for _array_element _outactors
      (`self.SetViewTargetWithBlend` _array_element Blend "VTBlend_EaseInOut" 2.0))))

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
  (if (and (== Id "Glass") (`KismetSystemLibrary.IsValid` (`self.GlassWidget`)))
    (return (and _returnvalue (>= _locationx _x) (<= _locationx _x_2) (>= _locationy _y) (<= _locationy _y_2)))
    (elif (and (== Id "Wheel") (`KismetSystemLibrary.IsValid` (`self.WheelWidget`)))
      (return (and _returnvalue (>= _locationx _x_3) (<= _locationx _x_4) (>= _locationy _y_3) (<= _locationy _y_4)))
      (else
        (return false)))))

(fn `SlotOffset`
  (params (Id :type Name))
  (returns (Y :type "Float (double-precision)"))
  (if (== Id "Glass")
    (return (select `bool` (`self.WheelRes`) :`true` -54.0))
    (elif (== Id "Wheel")
      (return (select `bool` (`self.GlassRes`) :`true` 54.0))
      (else
        (return 0.0)))))

(fn `UserConstructionScript`)
